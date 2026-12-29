"""Job boards with documented public APIs, turned into one common shape."""
import html
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

from .eligibility import JobFacts

PARSER_VERSION = "1"
BOARD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._%-]{0,99}$")
ENDPOINTS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
    "lever_eu": "https://api.eu.lever.co/v0/postings/{}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true",
}
TERMS = {
    "greenhouse": "https://docs.greenhouse.io/job-board.html",
    "lever": "https://github.com/lever/postings-api",
    "lever_eu": "https://github.com/lever/postings-api",
    "ashby": "https://developers.ashbyhq.com/docs/public-job-posting-api",
}
_BOARD_HOSTS = {
    "boards.greenhouse.io": "greenhouse", "job-boards.greenhouse.io": "greenhouse",
    "jobs.lever.co": "lever", "jobs.eu.lever.co": "lever_eu", "jobs.ashbyhq.com": "ashby",
}
_BLOCKS = ("p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article")


@dataclass
class Job:
    external_id: str
    url: str
    facts: JobFacts
    published_at: Optional[datetime] = None
    pay_min: Optional[float] = None
    pay_max: Optional[float] = None
    pay_currency: Optional[str] = None
    pay_unit: Optional[str] = None


def detect_board(url: str) -> Optional[tuple[str, str]]:
    """(kind, board) when a link is on a job board we can read through its API."""
    try:
        parts = urlparse(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https"):  # javascript://jobs.lever.co/... has a hostname too
        return None
    kind = _BOARD_HOSTS.get((parts.hostname or "").lower())
    board = parts.path.strip("/").split("/")[0]
    if kind == "greenhouse" and board == "embed":
        board = parse_qs(parts.query).get("for", [""])[0]
    return (kind, board) if kind and BOARD.match(board) else None


def html_to_text(markup: str | bytes) -> str:
    soup = BeautifulSoup(markup, "html.parser")
    for tag in soup(["script", "style", "noscript", "template", "iframe", "svg"]):
        tag.decompose()
    for tag in soup.find_all("br"):
        tag.replace_with("\n")
    for tag in soup.find_all(_BLOCKS):
        tag.insert_before("\n")
        tag.append("\n")
    lines = (re.sub(r"[ \t\xa0]+", " ", line).strip() for line in soup.get_text().splitlines())
    return "\n".join(line for line in lines if line)


def _when(value: Any) -> Optional[datetime]:
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000, timezone.utc)
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _web_url(value: Any) -> str:
    """Links from a feed end up clickable, so only http(s) is let through."""
    if not isinstance(value, str) or not re.match(r"https?://", value):
        raise ValueError("missing posting URL")
    return value


def _greenhouse(j: dict) -> Job:
    return Job(
        str(j["id"]), _web_url(j["absolute_url"]),
        # `content` is HTML that has itself been entity-escaped.
        JobFacts(j["title"], html_to_text(html.unescape(j.get("content") or "")),
                 (j.get("location") or {}).get("name") or ""),
        _when(j.get("first_published")),
    )


def _lever(j: dict) -> Job:
    cat = j.get("categories") or {}
    places = cat.get("allLocations") or [cat.get("location")]
    parts = [j.get("descriptionPlain") or html_to_text(j.get("description") or "")]
    for block in j.get("lists") or []:
        parts.append(f"{block.get('text', '').rstrip(':')}:\n{html_to_text(block.get('content') or '')}")
    parts.append(j.get("additionalPlain") or "")
    pay = j.get("salaryRange") or {}
    workplace = j.get("workplaceType") or ""
    return Job(
        j["id"], _web_url(j["hostedUrl"]),
        JobFacts(j["text"], "\n".join(p for p in parts if p), "; ".join(p for p in places if p),
                 "" if workplace == "unspecified" else workplace, cat.get("commitment") or ""),
        _when(j.get("createdAt")), pay.get("min"), pay.get("max"), pay.get("currency"), pay.get("interval"),
    )


def _ashby(j: dict) -> Job:
    country = (((j.get("address") or {}).get("postalAddress")) or {}).get("addressCountry")
    places = [j.get("location"), country, *((s or {}).get("location") for s in j.get("secondaryLocations") or [])]
    salary = next((c for c in (j.get("compensation") or {}).get("summaryComponents") or []
                   if c.get("compensationType") == "Salary"), {})
    url = _web_url(j["jobUrl"])
    return Job(
        str(j.get("id") or url), url,
        JobFacts(j["title"], j.get("descriptionPlain") or html_to_text(j.get("descriptionHtml") or ""),
                 "; ".join(dict.fromkeys(p for p in places if p)),
                 j.get("workplaceType") or ("Remote" if j.get("isRemote") else ""), j.get("employmentType") or ""),
        _when(j.get("publishedAt")), salary.get("minValue"), salary.get("maxValue"),
        salary.get("currencyCode"), salary.get("interval"),
    )


def parse_board(kind: str, body: bytes) -> tuple[list[Job], int]:
    """Returns (jobs, number of malformed postings skipped)."""
    data = json.loads(body)
    rows = data if kind.startswith("lever") else data["jobs"]
    if not isinstance(rows, list):
        raise ValueError("unexpected response shape")
    if kind == "ashby":
        rows = [r for r in rows if r.get("isListed", True)]
    parse = {"greenhouse": _greenhouse, "ashby": _ashby}.get(kind, _lever)
    jobs, skipped = [], 0
    for row in rows:
        try:
            jobs.append(parse(row))
        except (KeyError, TypeError, ValueError, AttributeError):
            skipped += 1
    return jobs, skipped
