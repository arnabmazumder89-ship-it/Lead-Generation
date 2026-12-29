import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..core.dependencies import current_profile
from ..database.session import get_db
from ..models import Claim, CvVersion, Profile
from ..services import radar

router = APIRouter(prefix="/profile", tags=["profile"])


class ProfileUpdate(BaseModel):
    display_name: str = Field(max_length=100)
    max_hours_per_week: int = Field(ge=1, le=80)
    full_time_allowed: bool
    outside_work_approved: bool


class CvIn(BaseModel):
    text: str = Field(min_length=50, max_length=100_000)


class Decision(BaseModel):
    status: Literal["pending", "confirmed", "rejected"]


def view(db: Session, p: Profile) -> dict:
    cv = radar.current_cv(db, p)
    return {
        "display_name": p.display_name, "max_hours_per_week": p.max_hours_per_week,
        "full_time_allowed": p.full_time_allowed, "outside_work_approved": p.outside_work_approved,
        "cv": cv and {"created_at": cv.created_at, "text": cv.parsed_text, "claims": [
            {"id": c.id, "skill": c.skill, "source_span": c.source_span, "status": c.status} for c in cv.claims]},
    }


@router.get("")
def get_profile(p: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    return view(db, p)


@router.put("")
def update_profile(data: ProfileUpdate, p: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    if data.outside_work_approved != p.outside_work_approved:
        radar.audit(db, "profile.outside_work_approved", p, value=data.outside_work_approved)
    data.display_name = " ".join(data.display_name.split())
    for key, value in data.model_dump().items():
        setattr(p, key, value)
    db.flush()
    radar.rescore(db)
    db.commit()
    return view(db, p)


@router.post("/cv")
def upload_cv(data: CvIn, p: Profile = Depends(current_profile), db: Session = Depends(get_db)):
    cv = radar.save_cv(db, p, data.text.replace("\0", ""))
    radar.audit(db, "cv.saved", cv)
    radar.rescore(db)
    db.commit()
    db.expire_all()
    return view(db, p)


@router.put("/claims/{claim_id}")
def decide_claim(claim_id: uuid.UUID, data: Decision, p: Profile = Depends(current_profile),
                 db: Session = Depends(get_db)):
    claim = db.get(Claim, claim_id)
    if not claim or db.get(CvVersion, claim.cv_version_id).profile_id != p.id:
        raise HTTPException(404, "Skill not found.")
    claim.status = data.status
    db.flush()
    radar.rescore(db)
    db.commit()
    return view(db, p)
