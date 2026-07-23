from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Index, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from ..core.time_utils import utcnow
from ..database.base import Base
from ..database.types import JSONType


class ActivityType(str, enum.Enum):
    """Activity type enumeration."""
    NOTE = "NOTE"
    EMAIL = "EMAIL"
    CALL = "CALL"
    MEETING = "MEETING"
    STATUS_CHANGE = "STATUS_CHANGE"
    ASSIGNMENT = "ASSIGNMENT"


class Activity(Base):
    """Activity model for tracking lead interactions."""
    __tablename__ = "activities"

    __table_args__ = (
        # The timeline reads one lead's activities newest-first.
        Index("idx_activities_lead_created", "lead_id", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    activity_type = Column(Enum(ActivityType), nullable=False)
    content = Column(String, nullable=False)
    extra_data = Column(JSONType, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    
    # Relationships
    lead = relationship("Lead", back_populates="activities")
    user = relationship("User", back_populates="activities")
