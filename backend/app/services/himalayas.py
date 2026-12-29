"""Contract and part-time jobs from Himalayas' public API, open worldwide or to India.

Terms (himalayas.app/terms#api): apply through the link they supply, credit
them with a visible link, don't pass jobs on, and remove jobs that close.
"""
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlencode

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.time_utils import utcnow
from ..models import Opportunity, Source
from . import adapters, fetcher, radar
from .skills import find_skills

API = "https://himalayas.app/jobs/api"
SITE = "https://himalayas.app/"
KIND = "himalayas"
PAGES = 2  # of 20 jobs, per search and scope
_GUID = re.compile(r"https://himalayas\.app/companies/([\w.-]+/jobs/[\w.-]+)")


def _get(path: str) -> dict:
    try:
        data = json.loads(fetcher.fetch_api(API + path))
        if isinstance(data, dict):
            return data
    except ValueError:
        pass
    raise fetcher.FetchError("bad_payload", "Himalayas returned data in an unexpected format.")


def _when(value) -> datetime | None:
    return datetime.fromtimestamp(value, timezone.utc) if isinstance(value, (int, float)) and value > 0 else None


def _job(raw: dict) -> tuple[str, str, adapters.Job] | None:
    """(company/jobs/slug, company name, job), or None if it is malformed or has expired."""
    match = _GUID.fullmatch(str(raw.get("guid") or ""))
    expires = _when(raw.get("expiryDate"))
    if not match or not raw.get("title") or not raw.get("companyName") or (expires and expires < utcnow()):
        return None
    link = str(raw.get("applicationLink") or "")
    facts = adapters.JobFacts(
        " ".join(raw["title"].split()), adapters.html_to_text(raw.get("description") or "")[:60_000],
        ", ".join(map(str, raw.get("locationRestrictions") or [])) or "Worldwide", "Remote", str(raw.get("employmentType") or ""))
    return match[1], raw["companyName"].strip(), adapters.Job(
        match[0], link if link.startswith(SITE) else match[0], facts, published_at=_when(raw.get("pubDate")),
        pay_min=raw.get("minSalary"), pay_max=raw.get("maxSalary"),
        pay_currency=str(raw.get("currency") or "")[:3] or None, pay_unit=raw.get("salaryPeriod"))


def search(db: Session, query: str, skills: set[str]) -> dict:
    """Save matching jobs as opportunities. Jobs that name none of the owner's skills are left out."""
    found: dict[str, tuple[str, adapters.Job]] = {}
    for scope in ({"worldwide": "true"}, {"country": "IN"}):
        for page in range(1, PAGES + 1):
            rows = _get("/search?" + urlencode({"q": query, "employment_type": "Contractor,Part Time",
                                                "sort": "recent", "page": page, **scope})).get("jobs") or []
            for path, company, job in filter(None, map(_job, rows)):
                if not skills or skills & find_skills(f"{job.facts.title}\n{job.facts.description}").keys():
                    found[path] = company, job
            if len(rows) < 20:
                break

    added, touched = 0, []
    for path, company, job in ((p, c, j) for p, (c, j) in found.items()):
        source = db.scalar(select(Source).where(Source.kind == KIND, Source.board == path))
        if copy := radar.find_copy(db, company, job.facts.title, source):
            if source:  # the same job has since turned up in another place
                for opp in db.scalars(select(Opportunity).where(Opportunity.source_id == source.id, Opportunity.id != copy.id,
                                                                Opportunity.status == "open")):
                    opp.status = "closed"
            continue
        if not source:
            slug = path.split("/")[0]
            company_id = db.scalar(select(Source.company_id).where(
                Source.kind == KIND, Source.board.startswith(f"{slug}/jobs/", autoescape=True)).limit(1))
            source = Source(kind=KIND, board=path, company_id=company_id or radar.get_or_create_company(db, company).id)
            db.add(source)
            db.flush()
        added += radar.ingest(db, source, job, "aggregator") == "created"
        touched.append(source.id)
    radar.rescore(db, Opportunity.source_id.in_(touched))
    return {"found": len(found), "added": added, "failed_engines": [], "where": "Himalayas"}


def is_live(path: str) -> bool:
    """Is this job still open? 410 means closed and 404 means gone."""
    try:
        return _job(_get(f"/companies/{path}").get("job") or {}) is not None
    except fetcher.FetchError as exc:
        if exc.code in ("not_found", "http_410"):
            return False
        raise
