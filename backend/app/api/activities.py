from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from ..database.session import get_db
from ..schemas.activity import ActivityCreate, ActivityResponse, ActivityListResponse
from ..models.activity import Activity
from ..models.user import User
from ..core.dependencies import get_current_user
from ..core.time_utils import utcnow

router = APIRouter(prefix="/activities", tags=["activities"])


@router.get("/lead/{lead_id}", response_model=ActivityListResponse)
async def get_lead_activities(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all activities for a specific lead."""
    activities = db.query(Activity).filter(
        Activity.lead_id == lead_id
    ).order_by(Activity.created_at.desc()).all()
    
    return ActivityListResponse(activities=activities, total=len(activities))


@router.post("", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
async def create_activity(
    activity_data: ActivityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new activity."""
    activity = Activity(
        lead_id=activity_data.lead_id,
        user_id=current_user.id,
        activity_type=activity_data.activity_type,
        content=activity_data.content,
        extra_data=activity_data.extra_data,
        created_at=utcnow()
    )
    
    db.add(activity)
    db.commit()
    db.refresh(activity)
    
    return activity


@router.get("/{activity_id}", response_model=ActivityResponse)
async def get_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific activity by ID."""
    activity = db.query(Activity).filter(Activity.id == activity_id).first()
    
    if not activity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found"
        )
    
    return activity


@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete an activity."""
    activity = db.query(Activity).filter(Activity.id == activity_id).first()
    
    if not activity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found"
        )
    
    # Only allow deletion by the user who created it or admins
    if activity.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this activity"
        )
    
    db.delete(activity)
    db.commit()
