from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, Any, List
from ..models.activity import ActivityType


class ActivityCreate(BaseModel):
    """Schema for creating an activity."""
    lead_id: int
    activity_type: ActivityType
    content: str
    extra_data: Optional[Dict[str, Any]] = None


class ActivityResponse(BaseModel):
    """Schema for activity response."""
    id: int
    lead_id: int
    user_id: int
    activity_type: ActivityType
    content: str
    extra_data: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ActivityListResponse(BaseModel):
    """Schema for list of activities."""
    activities: List[ActivityResponse]
    total: int
