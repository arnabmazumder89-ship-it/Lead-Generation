import uuid
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from ..core.config import settings
from ..core.dependencies import current_user
from ..core.time_utils import utcnow
from ..database.session import get_db
from ..core.dependencies import current_profile
from ..models import Opportunity, Profile, Prospect, Run, Source
from ..services import adapters, demo, fetcher, prospects, radar

router = APIRouter(tags=["discovery"], dependencies=[Depends(current_user)])
ACTIVE = ("queued", "leased", "retry_wait")


class SourceIn(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)
    website: Optional[HttpUrl] = None
    kind: Literal["greenhouse", "lever", "lever_eu", "ashby"]
    board: str = Field(max_length=100)


class SourceUpdate(BaseModel):
    enabled: bool
    terms_reviewed: bool = False


class ManualJob(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)
    url: HttpUrl
    title: str = Field(min_length=1, max_length=300)
    location: str = Field(default="", max_length=300)
    employment_type: str = Field(default="", max_length=100)
    description: str = Field(default="", max_length=60_000)


def source_view(s: Source) -> dict:
    return {"id": s.id, "company": s.company.name, "kind": s.kind, "board": s.board, "enabled": s.enabled,
            "reviewed_at": s.reviewed_at, "disabled_reason": s.disabled_reason, "terms_url": adapters.TERMS.get(s.kind)}


def run_view(r: Run) -> dict:
    return {"id": r.id, "company": r.source.company.name, "kind": r.source.kind, "status": r.status,
            "attempts": r.attempts, "counts": r.counts, "error": r.error_message, "created_at": r.created_at,
            "ended_at": r.ended_at, "next_attempt_at": r.next_attempt_at if r.status == "retry_wait" else None}


def find_source(db: Session, source_id: uuid.UUID) -> Source:
    source = db.get(Source, source_id)
    if not source or source.kind not in adapters.ENDPOINTS:
        raise HTTPException(404, "Source not found.")
    return source


@router.get("/sources")
def list_sources(db: Session = Depends(get_db)):
    rows = db.scalars(select(Source).options(joinedload(Source.company))
                      .where(Source.kind.in_(adapters.ENDPOINTS)).order_by(Source.created_at)).all()
    return {"discovery_enabled": settings.DISCOVERY_ENABLED, "items": [source_view(s) for s in rows]}


@router.post("/sources", status_code=201)
def add_source(data: SourceIn, db: Session = Depends(get_db)):
    board = data.board.strip()
    if not adapters.BOARD.match(board):
        raise HTTPException(422, "Use the board name from the job page address, for example 'acme'.")
    company = radar.get_or_create_company(db, data.company_name.strip(), str(data.website) if data.website else None)
    source = Source(company_id=company.id, kind=data.kind, board=board)
    db.add(source)
    try:
        radar.audit(db, "source.added", source, kind=data.kind, board=board)
        prospects.mark_added(db, f"{data.kind}:{board.lower()}")
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That job board is already in your list.")
    return source_view(source)


@router.patch("/sources/{source_id}")
def update_source(source_id: uuid.UUID, data: SourceUpdate, db: Session = Depends(get_db)):
    source = find_source(db, source_id)
    if data.enabled and not data.terms_reviewed:
        raise HTTPException(422, "Confirm that you have checked the source's terms first.")
    source.enabled = data.enabled
    if data.enabled:
        source.reviewed_at, source.disabled_reason = utcnow(), None
    radar.audit(db, "source.enabled" if data.enabled else "source.disabled", source)
    db.commit()
    return source_view(source)


@router.post("/discoveries", status_code=202)
def discover(db: Session = Depends(get_db)):
    """Queue one run per enabled source that is not already queued."""
    if not settings.DISCOVERY_ENABLED:
        raise HTTPException(409, "Discovery is off. Set DISCOVERY_ENABLED=true in backend/.env and restart.")
    sources = db.scalars(select(Source).where(
        Source.enabled, Source.kind.in_(adapters.ENDPOINTS),
        ~select(Run.id).where(Run.source_id == Source.id, Run.status.in_(ACTIVE)).exists()).with_for_update()).all()
    db.add_all(Run(source_id=s.id) for s in sources)
    db.commit()
    return {"queued": len(sources)}


@router.get("/runs")
def list_runs(db: Session = Depends(get_db)):
    rows = db.scalars(select(Run).options(joinedload(Run.source).joinedload(Source.company))
                      .order_by(Run.created_at.desc()).limit(25)).all()
    return [run_view(r) for r in rows]


@router.post("/runs/{run_id}/cancel")
def cancel_run(run_id: uuid.UUID, db: Session = Depends(get_db)):
    run = db.get(Run, run_id, with_for_update=True)
    if not run:
        raise HTTPException(404, "Run not found.")
    if run.status not in ACTIVE:
        raise HTTPException(409, "That run has already finished.")
    run.status, run.ended_at, run.lease_until = "cancelled", utcnow(), None
    db.commit()
    return run_view(run)


@router.post("/opportunities", status_code=201)
def add_manual(data: ManualJob, db: Session = Depends(get_db)):
    """Add one posting by hand. With no pasted text, the page itself is read."""
    url, trust, text = str(data.url), "owner_supplied", data.description.strip()
    if not text:
        if not settings.DISCOVERY_ENABLED:
            raise HTTPException(409, "Discovery is off, so the page can't be read. Paste the job text instead.")
        try:
            body, url = fetcher.fetch_page(url)
        except fetcher.FetchError as exc:
            raise HTTPException(422, f"{exc.message} Paste the job text instead.")
        text, trust = adapters.html_to_text(body)[:60_000], "first_party"
        if len(text) < 200:
            raise HTTPException(422, "The page has almost no readable text. Paste the job text instead.")
    source = prospects.store_job(db, data.company_name, url, data.title, text, trust, data.location, data.employment_type)
    prospects.mark_added(db, str(data.url))
    radar.rescore(db, Opportunity.source_id == source.id)
    opp_id = db.scalar(select(Opportunity.id).where(Opportunity.source_id == source.id))
    db.commit()
    return {"id": opp_id}


# ---------------------------------------------------------------- prospects

class SearchIn(BaseModel):
    query: str = Field(min_length=2, max_length=200)
    provider: Literal["hackernews", "web"] = "hackernews"


class CsvIn(BaseModel):
    text: str = Field(min_length=1, max_length=2_000_000)


class ProspectUpdate(BaseModel):
    status: Literal["new", "dismissed"]


@router.get("/prospects")
def list_prospects(profile: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    rows = db.scalars(select(Prospect).where(Prospect.status == "new")
                      .order_by(Prospect.kind.is_(None), Prospect.created_at.desc(), Prospect.id).limit(200)).all()
    return {
        "problems": {p: prospects.search_problem(p) for p in ("hackernews", "web")},
        "suggestions": prospects.suggest_queries([c.skill for c in radar.confirmed_claims(db, profile)]),
        "items": [{"id": p.id, "url": p.url, "title": p.title, "company_name": p.company_name, "snippet": p.snippet,
                   "origin": p.origin, "location": prospects.heading_location(p.title) if p.origin == "Hacker News" else "", "kind": p.kind, "board": p.board} for p in rows],
    }


@router.patch("/prospects/{prospect_id}")
def update_prospect(prospect_id: uuid.UUID, data: ProspectUpdate, db: Session = Depends(get_db)):
    prospect = db.get(Prospect, prospect_id)
    if not prospect:
        raise HTTPException(404, "That link is no longer in the list.")
    prospect.status = data.status
    db.commit()
    return {"status": prospect.status}


@router.post("/searches")
def search(data: SearchIn, db: Session = Depends(get_db)):
    try:
        result = prospects.search(db, data.provider, " ".join(data.query.split()))
    except prospects.SearchError as exc:
        raise HTTPException(409, str(exc))
    db.commit()
    return result


@router.post("/imports/csv")
def import_csv(data: CsvIn, db: Session = Depends(get_db)):
    try:
        result = prospects.import_csv(db, data.text)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    radar.rescore(db)
    db.commit()
    return result


@router.post("/demo")
def load_demo(db: Session = Depends(get_db)):
    count = demo.load(db)
    db.commit()
    return {"loaded": count}


@router.delete("/demo")
def remove_demo(db: Session = Depends(get_db)):
    demo.remove(db)
    db.commit()
    return {"ok": True}
