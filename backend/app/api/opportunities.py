import uuid
from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, joinedload

from ..core.dependencies import current_profile, current_user
from ..core.time_utils import utcnow
from ..database.session import get_db
from ..models import AuditEvent, Clearance, Company, Document, Draft, Evidence, Match, Opportunity, Profile
from ..services import drafting, radar, scoring

router = APIRouter(tags=["opportunities"], dependencies=[Depends(current_user)])
CONFIRMED = ("confirmed_india", "confirmed_worldwide")


class StatusUpdate(BaseModel):
    status: Literal["open", "dismissed"]


class CompanyUpdate(BaseModel):
    do_not_contact: bool


class ClearanceIn(BaseModel):
    state: Literal["pending", "cleared", "blocked"]
    scope: Literal["company", "opportunity"] = "opportunity"
    note: str = Field(default="", max_length=1000)
    owner_attestation: bool = False
    expires_at: Optional[datetime] = None

    @field_validator("expires_at")
    @classmethod
    def aware(cls, value):
        if value and value.tzinfo is None:
            raise ValueError("needs a timezone")
        return value


class DraftIn(BaseModel):
    use_model: bool = False


class RevisionIn(BaseModel):
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=5000)


class ExportIn(BaseModel):
    content_hash: str


def find(db: Session, opp_id: uuid.UUID) -> Opportunity:
    opp = db.get(Opportunity, opp_id)
    if not opp:
        raise HTTPException(404, "Opportunity not found.")
    return opp


# A pitch offers contract help, so a full-time post doesn't exclude it.
EXCLUDED = or_(Opportunity.geographic_status == "restricted",
               and_(Opportunity.engagement_status == "incompatible", ~Opportunity.is_pitch))


def row(o: Opportunity) -> dict:
    return {
        "id": o.id, "title": o.title, "company": o.company.name, "is_demo": o.company.is_demo,
        "url": o.canonical_url, "location": o.location_raw, "workplace": o.workplace,
        "employment_type": o.employment_type, "geography": o.geographic_status, "engagement": o.engagement_status,
        "excluded": o.geographic_status == "restricted" or (o.engagement_status == "incompatible" and not o.is_pitch),
        "is_pitch": o.is_pitch,
        "status": o.status, "score": o.match.score if o.match else None, "last_verified_at": o.last_verified_at,
        "stale": utcnow() - o.last_verified_at > radar.STALE_AFTER,
        "pay": {"min": o.pay_min, "max": o.pay_max, "currency": o.pay_currency, "unit": o.pay_unit}
        if o.pay_min is not None or o.pay_max is not None else None,
    }


def draft_view(db: Session, draft: Optional[Draft], opp: Opportunity, profile: Profile) -> Optional[dict]:
    if not draft:
        return None
    latest = draft.revisions[-1]
    return {
        "id": draft.id, "opportunity_id": opp.id, "title": opp.title, "company": opp.company.name,
        "is_demo": opp.company.is_demo, "revision_no": latest.revision_no, "subject": latest.subject,
        "body": latest.body, "author": latest.author, "claim_refs": latest.claim_refs,
        "content_hash": latest.content_hash, "created_at": latest.created_at,
        "blockers": drafting.export_blockers(db, opp, profile, latest),
    }


@router.get("/opportunities")
def list_opportunities(
    q: str = Query("", max_length=200),
    geography: Literal["", "confirmed", "conditional", "unknown", "restricted"] = "",
    status: Literal["open", "closed", "dismissed"] = "open",
    include_excluded: bool = False,
    min_score: int = Query(0, ge=0, le=100),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = (select(Opportunity).join(Opportunity.company).outerjoin(Opportunity.match)
             .where(Opportunity.status == status))
    if q.strip():
        like = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.where(or_(Opportunity.title.ilike(like), Company.name.ilike(like), Opportunity.description.ilike(like)))
    if geography:
        query = query.where(Opportunity.geographic_status.in_(CONFIRMED if geography == "confirmed" else (geography,)))
    if not include_excluded:
        query = query.where(~EXCLUDED if geography != "restricted" else
                            or_(Opportunity.engagement_status != "incompatible", Opportunity.is_pitch))
    if min_score:
        query = query.where(Match.score >= min_score)
    total = db.scalar(select(func.count()).select_from(query.with_only_columns(Opportunity.id).subquery()))
    rows = db.scalars(query.options(joinedload(Opportunity.company), joinedload(Opportunity.match))
                      .order_by(Match.score.desc().nulls_last(), Opportunity.last_verified_at.desc(), Opportunity.id)
                      .limit(limit).offset(offset)).all()
    return {"total": total, "items": [row(o) for o in rows]}


@router.get("/opportunities/{opp_id}")
def get_opportunity(opp_id: uuid.UUID, profile: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    opp = find(db, opp_id)
    doc = db.get(Document, opp.document_id)
    evidence = db.scalars(select(Evidence).where(Evidence.document_id == doc.id)
                          .order_by(Evidence.purpose, Evidence.start_offset)).all()
    reviews = db.scalars(select(Clearance).where(
        Clearance.company_id == opp.company_id,
        or_(Clearance.opportunity_id.is_(None), Clearance.opportunity_id == opp.id)).order_by(Clearance.reviewed_at.desc())).all()
    draft = db.scalar(select(Draft).where(Draft.opportunity_id == opp.id))
    return {
        **row(opp), "company_id": opp.company_id, "do_not_contact": opp.company.do_not_contact,
        "description": opp.description, "source_kind": opp.source.kind, "trust_level": doc.trust_level,
        "captured_at": doc.fetched_at, "content_hash": doc.content_hash,
        "match": opp.match and {"score": opp.match.score, "components": opp.match.components,
                                "weights": scoring.WEIGHTS, "requirements": opp.match.requirements,
                                "missing": opp.match.missing, "version": opp.match.scoring_version},
        "evidence": [{"id": e.id, "purpose": e.purpose, "note": e.note, "excerpt": e.excerpt} for e in evidence],
        "clearance": radar.clearance_state(db, opp),
        "clearance_reviews": [{"id": r.id, "state": r.state, "scope": "opportunity" if r.opportunity_id else "company",
                               "note": r.note, "reviewed_at": r.reviewed_at, "expires_at": r.expires_at,
                               "revoked_at": r.revoked_at} for r in reviews],
        "draft": draft_view(db, draft, opp, profile),
    }


@router.patch("/opportunities/{opp_id}")
def set_status(opp_id: uuid.UUID, data: StatusUpdate, db: Session = Depends(get_db)):
    opp = find(db, opp_id)
    if opp.status == "closed":
        raise HTTPException(409, "This posting has closed.")
    opp.status = data.status
    db.commit()
    return {"status": opp.status}


@router.patch("/companies/{company_id}")
def set_do_not_contact(company_id: uuid.UUID, data: CompanyUpdate, db: Session = Depends(get_db)):
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Company not found.")
    company.do_not_contact = data.do_not_contact
    radar.audit(db, "company.do_not_contact", company, value=data.do_not_contact)
    db.commit()
    return {"do_not_contact": company.do_not_contact}


@router.post("/opportunities/{opp_id}/clearances", status_code=201)
def add_clearance(opp_id: uuid.UUID, data: ClearanceIn, db: Session = Depends(get_db)):
    opp = find(db, opp_id)
    if data.state == "cleared":
        if not data.owner_attestation:
            raise HTTPException(422, "Confirm that you have the approval before recording it.")
        if not data.expires_at or data.expires_at <= utcnow():
            raise HTTPException(422, "A clearance needs an expiry date in the future.")
    review = Clearance(company_id=opp.company_id, opportunity_id=opp.id if data.scope == "opportunity" else None,
                       state=data.state, note=data.note, owner_attestation=data.owner_attestation,
                       expires_at=data.expires_at)
    db.add(review)
    radar.audit(db, "clearance.recorded", review, state=data.state, scope=data.scope)
    db.commit()
    return {"clearance": radar.clearance_state(db, opp)}


@router.post("/clearances/{review_id}/revoke")
def revoke_clearance(review_id: uuid.UUID, db: Session = Depends(get_db)):
    review = db.get(Clearance, review_id)
    if not review:
        raise HTTPException(404, "Review not found.")
    review.revoked_at = review.revoked_at or utcnow()
    radar.audit(db, "clearance.revoked", review)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------- drafts

def find_draft(db: Session, draft_id: uuid.UUID) -> Draft:
    # Locked, so an edit can't slip in between checking a revision and exporting it.
    draft = db.get(Draft, draft_id, with_for_update=True)
    if not draft:
        raise HTTPException(404, "Draft not found.")
    return draft


@router.post("/opportunities/{opp_id}/draft", status_code=201)
def create_draft(opp_id: uuid.UUID, data: DraftIn, profile: Profile = Depends(current_profile),
                 db: Session = Depends(get_db)):
    opp = find(db, opp_id)
    try:
        draft = drafting.generate(db, opp, profile, data.use_model)
    except drafting.DraftError as exc:
        db.rollback()
        raise HTTPException(409, str(exc))
    radar.audit(db, "draft.generated", draft, model=data.use_model)
    db.commit()
    db.refresh(draft)
    return draft_view(db, draft, opp, profile)


@router.get("/drafts")
def list_drafts(profile: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    drafts = db.scalars(select(Draft).order_by(Draft.created_at.desc()).limit(100)).all()
    return [draft_view(db, d, d.opportunity, profile) for d in drafts]


@router.post("/drafts/{draft_id}/revisions", status_code=201)
def edit_draft(draft_id: uuid.UUID, data: RevisionIn, profile: Profile = Depends(current_profile),
               db: Session = Depends(get_db)):
    draft = find_draft(db, draft_id)
    drafting.add_revision(db, draft, data.subject, data.body, [], "owner")
    db.commit()
    db.refresh(draft)
    return draft_view(db, draft, draft.opportunity, profile)


@router.post("/drafts/{draft_id}/export")
def export_draft(draft_id: uuid.UUID, data: ExportIn, profile: Profile = Depends(current_profile),
                 db: Session = Depends(get_db)):
    """Hand the text to the owner to send themselves. Nothing here sends anything."""
    draft = find_draft(db, draft_id)
    latest = draft.revisions[-1]
    if latest.content_hash != data.content_hash:
        raise HTTPException(409, "The draft has changed since you opened it. Review the latest version.")
    if blockers := drafting.export_blockers(db, draft.opportunity, profile, latest):
        raise HTTPException(409, " ".join(b["message"] for b in blockers))
    radar.audit(db, "draft.exported", draft, revision=latest.revision_no, content_hash=latest.content_hash)
    db.commit()
    return {"text": f"Subject: {latest.subject}\n\n{latest.body}\n", "apply_url": draft.opportunity.canonical_url}


# ----------------------------------------------------------------- overview

@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    def count(*where):
        return db.scalar(select(func.count()).select_from(Opportunity).where(Opportunity.status == "open", *where))

    geo, eng = Opportunity.geographic_status, Opportunity.engagement_status
    eligible = geo.in_(CONFIRMED) & (eng == "compatible")
    return {
        "open": count(), "eligible": count(eligible), "excluded": count(EXCLUDED),
        "needs_review": count(~EXCLUDED, ~eligible),
        "drafts": db.scalar(select(func.count()).select_from(Draft)),
        "has_demo": bool(db.scalar(select(Company.id).where(Company.is_demo).limit(1))),
    }


@router.get("/audit")
def audit_log(db: Session = Depends(get_db)):
    events = db.scalars(select(AuditEvent).order_by(AuditEvent.occurred_at.desc()).limit(50)).all()
    return [{"id": e.id, "action": e.action, "details": e.details, "occurred_at": e.occurred_at} for e in events]
