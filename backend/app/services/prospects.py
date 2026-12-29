"""Find leads by web search or CSV, and queue them for the owner to review.

A search snippet is never treated as fact: it is shown as a lead and is not
scored. Hacker News posts are complete, so the rules sort them, but nothing is
hidden or counted as an opportunity until the owner adds it.
"""
import csv
import io
import json
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import urlencode

import requests
from bs4 import BeautifulSoup
from pydantic import HttpUrl, TypeAdapter, ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ..core.config import is_local, settings
from ..core.time_utils import utcnow
from ..models import Profile, Prospect, SavedSearch, Source
from . import adapters, eligibility, fetcher, radar

MAX_ROWS = 500
HN_API = "https://hn.algolia.com/api/v1"
HN_ORIGIN = "Hacker News"
HN_THREADS = 3  # months of "Who is hiring?" to search
SEARCH_INTERVAL_SECONDS = 5
_search_lock = threading.Lock()
_last_search = float("-inf")
_WHERE = re.compile(r"\b(?:remote|on-?\s?site|hybrid|in-?office|worldwide|anywhere|global|India)\b", re.I)
_url = TypeAdapter(HttpUrl)


class SearchError(Exception):
    pass


def store_job(db: Session, company_name: str, url: str, title: str, text: str, trust: str,
              location: str = "", employment_type: str = "") -> Source:
    """Save one posting that did not come from a job board API."""
    source = db.scalar(select(Source).where(Source.kind == "manual", Source.board == url))
    if not source:
        # The URL may be a job board's, not the company's, so it can't identify the company.
        company = radar.get_or_create_company(db, company_name.strip())
        source = Source(company_id=company.id, kind="manual", board=url)
        db.add(source)
        db.flush()
    facts = adapters.JobFacts(" ".join(title.split()), text, " ".join(location.split()), "", " ".join(employment_type.split()))
    radar.ingest(db, source, adapters.Job(url, url, facts), trust)
    return source


def mark_added(db: Session, key: str) -> None:
    db.execute(update(Prospect).where(Prospect.dedupe_key == key).values(status="added"))


def add(db: Session, url: str, title: str, origin: str, company_name: str = "", snippet: str = "",
        posted_at: Optional[datetime] = None) -> bool:
    """Queue a link once. False if it is already known, including if it was dismissed.

    Links end up clickable, so this is where anything but http(s) is stopped.
    """
    try:
        url = str(_url.validate_python(url))
    except ValidationError:
        return False
    found = adapters.detect_board(url)
    kind, board = found or (None, None)
    known = (Source.kind == kind) & (Source.board.ilike(board.replace("\\", "\\\\").replace("_", r"\_").replace("%", r"\%"))) \
        if found else (Source.kind == "manual") & (Source.board == url)
    if db.scalar(select(Source.id).where(known).limit(1)):
        return False
    row = db.scalar(insert(Prospect).values(
        dedupe_key=f"{kind}:{board.lower()}" if found else url, url=url, title=title[:300] or url[:300],
        company_name=company_name[:200], snippet=snippet, origin=origin, kind=kind, board=board,
        posted_at=posted_at,
    ).on_conflict_do_nothing(index_elements=["dedupe_key"]).returning(Prospect.id))
    return row is not None


# -------------------------------------------------------------------- search

def suggest_queries(skills: list[str]) -> dict[str, list[str]]:
    """Starting points. Only skill names go into a query, never anything personal."""
    top = [s for s in ("React", "RAG", "Python", "n8n", "TypeScript", "Django") if s in skills][:4] or skills[:4]
    return {"hackernews": [f"{s} contract" for s in top]
            + ["part-time", "fractional", "freelance", "remote worldwide", "remote India"],
            "web": [f"{s} contract developer worldwide remote startup" for s in top]
            + ["AI startup contract developer worldwide remote"]}


def search_problem(provider: str) -> Optional[str]:
    if not settings.DISCOVERY_ENABLED:
        return "Internet access is off. Set DISCOVERY_ENABLED=true in backend/.env and restart the backend."
    if provider == "hackernews":
        return None
    if not settings.SEARXNG_URL:
        return "Web search isn't set up. The README has the steps, under Web search."
    if not is_local(settings.SEARXNG_URL):
        return "SEARXNG_URL must point at this machine."
    return None


def heading_location(title: str) -> str:
    """The parts of "Company | Role | Remote (US) | $100k" that say where."""
    parts = (p.strip() for p in title.split("|")[1:])
    return "; ".join(p for p in parts if _WHERE.search(p))[:300]


def _hackernews(db: Session, query: str) -> dict:
    """Search the latest monthly "Who is hiring?" threads through HN's public search API."""
    def get(path: str, **params) -> list[dict]:
        try:
            return json.loads(fetcher.fetch_api(f"{HN_API}/{path}?{urlencode(params)}"))["hits"]
        except fetcher.FetchError as exc:
            raise SearchError(f"Hacker News search: {exc.message}")
        except (ValueError, KeyError, TypeError):
            raise SearchError("Hacker News search returned data in an unexpected format.")

    stories = get("search_by_date", tags="story,author_whoishiring", hitsPerPage=10)
    threads = [str(int(s["objectID"])) for s in stories if "Who is hiring" in (s.get("title") or "")][:HN_THREADS]
    if not threads:
        raise SearchError("No recent hiring thread was found on Hacker News.")
    # Replies are discussion; only top-level comments are job posts.
    posts = [h for h in get("search", tags=f"comment,({','.join('story_' + t for t in threads)})",
                             query=query, hitsPerPage=100)
             if str(h.get("parent_id")) in threads and h.get("comment_text")]
    posts.sort(key=lambda h: h.get("created_at_i") or 0, reverse=True)
    added = 0
    for post in posts:
        soup = BeautifulSoup(post["comment_text"], "html.parser")
        board = next((a["href"] for a in soup.find_all("a", href=True) if adapters.detect_board(a["href"])), None)
        text = adapters.html_to_text(post["comment_text"])
        # Closed posts, and people looking for work who posted in the wrong thread.
        if not text or re.match(r"\W*(?:applications? closed|closed|filled|seeking (?:work|freelance)\b|location:)", text, re.I):
            continue
        heading = text.split("\n", 1)[0][:300]
        # Companies repeat the same post every month. Keep the first one seen, which is the newest.
        if "|" in heading and db.scalar(select(Prospect.id).where(
                Prospect.origin == HN_ORIGIN, func.lower(Prospect.title) == heading.lower()).limit(1)):
            continue
        posted = post.get("created_at_i")
        added += add(db, board or f"https://news.ycombinator.com/item?id={int(post['objectID'])}", heading,
                     HN_ORIGIN, heading.split("|")[0].strip() if "|" in heading else "", text[:6000],
                     datetime.fromtimestamp(posted, timezone.utc) if posted else None)
    return {"found": len(posts), "added": added, "failed_engines": [],
            "where": f"the last {len(threads)} Hacker News hiring threads"}


def review_list(db: Session, profile: Profile, limit: int = 200) -> tuple[int, list[dict]]:
    """(how many are waiting, the best ones first). Posts that rule the owner out sink; none are hidden."""
    # ponytail: re-reads every waiting post per request; store the verdict if thousands pile up.
    items = []
    for p in db.scalars(select(Prospect).where(Prospect.status == "new")):
        geography, engagement, fit = None, None, 0.0
        location = heading_location(p.title) if p.origin == HN_ORIGIN else ""
        if p.origin == HN_ORIGIN:
            verdict = eligibility.assess(eligibility.JobFacts(p.title, p.snippet, location),
                                         profile.max_hours_per_week, profile.full_time_allowed)
            geography, engagement, fit = verdict.geography, verdict.engagement, verdict.engagement_fit
        items.append({"id": p.id, "url": p.url, "title": p.title, "company_name": p.company_name, "snippet": p.snippet,
                      "origin": p.origin, "location": location, "kind": p.kind, "board": p.board,
                      "posted_at": p.posted_at, "found_at": p.created_at,
                      "geography": geography, "engagement": engagement, "fit": fit})
    items.sort(key=lambda i: (
        i["geography"] == "restricted" or i["engagement"] == "incompatible",
        -((i["geography"] or "").startswith("confirmed") + i["fit"]),
        i["kind"] is None,
        -(i["posted_at"] or i["found_at"]).timestamp()))
    return len(items), items[:limit]


def run_due_search(db: Session) -> bool:
    """Run one saved search that is due. False if there is none."""
    now = utcnow()
    saved = db.scalar(select(SavedSearch).where(SavedSearch.next_run_at <= now)
                      .order_by(SavedSearch.next_run_at).limit(1).with_for_update(skip_locked=True))
    if not saved:
        return False
    # Moving the time on is the claim. After a failure or a crash, it is tried again in an hour.
    search_id, query, saved.next_run_at = saved.id, saved.query, now + timedelta(hours=1)
    db.commit()
    try:
        done = {"added": search(db, "hackernews", query)["added"], "error": None, "next_run_at": utcnow() + timedelta(days=1)}
    except SearchError as exc:
        db.rollback()
        done = {"error": str(exc)}
    # An UPDATE, because the owner may have removed it meanwhile.
    db.execute(update(SavedSearch).where(SavedSearch.id == search_id).values(last_run_at=utcnow(), **done))
    db.commit()
    return True


def _query_searxng(query: str) -> dict:
    global _last_search
    with _search_lock:  # one search at a time, spaced out, so upstream engines aren't hammered
        time.sleep(max(0, _last_search + SEARCH_INTERVAL_SECONDS - time.monotonic()))
        try:
            r = requests.get(settings.SEARXNG_URL.rstrip("/") + "/search", params={"q": query, "format": "json"},
                             timeout=(5, 30), allow_redirects=False)
            if r.status_code == 403:
                raise SearchError("SearXNG refused the request. Check that 'json' is listed under search formats.")
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as exc:
            raise SearchError(f"SearXNG did not answer ({type(exc).__name__}). Check that it is running.")
        finally:
            _last_search = time.monotonic()


def search(db: Session, provider: str, query: str) -> dict:
    if problem := search_problem(provider):
        raise SearchError(problem)
    if provider == "hackernews":
        return _hackernews(db, query)
    data = _query_searxng(query)
    results = data.get("results") or []
    failed = [str(e[0]) for e in data.get("unresponsive_engines") or [] if e]
    if not results and failed:
        raise SearchError(f"No search engine answered ({', '.join(failed)}). Wait a while and try again.")
    added = 0
    for r in results[:50]:
        try:
            url = str(_url.validate_python(r.get("url")))
        except ValidationError:
            continue
        if fetcher.is_manual_only(url):  # big listing sites: noise here, and not ours to read
            continue
        added += add(db, url, _clean(r.get("title")), query, snippet=_clean(r.get("content"))[:500])
    return {"found": len(results[:50]), "added": added, "failed_engines": failed, "where": "the web"}


# ----------------------------------------------------------------------- csv

_COLUMNS = {
    "company": ("company", "company name", "organisation", "organization"),
    "url": ("url", "link", "job url", "careers url", "careers page", "job board"),
    "website": ("website", "company website", "homepage"),
    "title": ("title", "job title", "role"),
    "location": ("location",),
    "employment_type": ("employment type", "contract type", "type"),
    "description": ("description", "job description", "text"),
}


def _clean(value) -> str:
    return " ".join(str(value or "").replace("\0", "").split())


def import_csv(db: Session, text: str) -> dict:
    """Rows become a job board (off), a job (if the text is there) or a link to review."""
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff").replace("\0", ""), newline=""), strict=True)
    try:
        rows = [(reader.line_num, row) for row in reader if any(cell.strip() for cell in row)]
    except csv.Error as exc:
        raise ValueError(f"The file isn't valid CSV near line {reader.line_num}: {exc}.")
    if not rows:
        raise ValueError("The file is empty.")
    header = [" ".join(h.replace("_", " ").lower().split()) for h in rows[0][1]]
    index = {field: next((header.index(n) for n in names if n in header), None) for field, names in _COLUMNS.items()}
    if index["company"] is None or (index["url"] is None and index["website"] is None):
        raise ValueError("The first line must name the columns, including 'company' and either 'url' or 'website'.")
    if len(rows) - 1 > MAX_ROWS:
        raise ValueError(f"Import at most {MAX_ROWS} rows at a time.")

    counts, errors = {"boards": 0, "jobs": 0, "links": 0, "duplicates": 0}, []
    for line, cells in rows[1:]:
        row = {f: cells[i].strip() if i is not None and i < len(cells) else "" for f, i in index.items()}
        company, title = _clean(row["company"])[:200], _clean(row["title"])[:300]
        if not company:
            errors.append({"line": line, "message": "No company name."})
            continue
        try:
            website = str(_url.validate_python(row["website"])) if row["website"] else None
            url = str(_url.validate_python(row["url"])) if row["url"] else website
        except ValidationError:
            errors.append({"line": line, "message": "The address must start with http:// or https://."})
            continue
        if not url:
            errors.append({"line": line, "message": "No web address."})
        elif title and row["description"]:
            store_job(db, company, url, title, row["description"][:60_000], "owner_supplied",
                      row["location"][:300], row["employment_type"][:100])
            mark_added(db, url)
            counts["jobs"] += 1
        elif not add(db, url, title or company, "CSV import", company):
            counts["duplicates"] += 1
        elif found := adapters.detect_board(url):
            source = Source(company_id=radar.get_or_create_company(db, company, website).id, kind=found[0], board=found[1])
            db.add(source)
            radar.audit(db, "source.added", source, kind=found[0], board=found[1])
            mark_added(db, f"{found[0]}:{found[1].lower()}")
            counts["boards"] += 1
        else:
            counts["links"] += 1
    return {**counts, "errors": errors}
