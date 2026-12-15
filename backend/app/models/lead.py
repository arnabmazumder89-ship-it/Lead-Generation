from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Index, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from ..core.time_utils import utcnow
from ..database.base import Base
from ..database.types import JSONType


class LeadStatus(str, enum.Enum):
    """Lead status enumeration."""
    NEW = "NEW"
    CONTACTED = "CONTACTED"
    QUALIFIED = "QUALIFIED"
    DEMO_BOOKED = "DEMO_BOOKED"
    PILOT = "PILOT"
    CONVERTED = "CONVERTED"
    LOST = "LOST"


class Lead(Base):
    """Lead model matching the database schema."""
    __tablename__ = "leads"

    # Declared here rather than in a setup script so create_all() and Alembic
    # both emit them — the schema must not depend on which entry point ran.
    __table_args__ = (
        # Every list query is tenant-scoped and usually status-filtered.
        Index("idx_leads_tenant_status", "tenant_id", "status"),
        Index("idx_leads_source", "source"),
        Index("idx_leads_created_at", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)  # Multi-tenant isolation
    
    # Lead Details
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, index=True)  # Removed unique constraint for multi-tenancy
    phone = Column(String, nullable=False)
    source = Column(String, nullable=False)  # e.g., "apollo", "linkedin", "upwork", "website"
    company_size = Column(Integer, nullable=True)
    status = Column(SQLEnum(LeadStatus), default=LeadStatus.NEW, nullable=False)
    lead_score = Column(Integer, default=0, nullable=False)
    # Attributed breakdown behind lead_score: overall, per-axis sub-scores
    # (fit/intent/reachability), a plain-language summary, and the list of
    # reasons. Nullable so pre-scoring rows read cleanly; the migration
    # backfills existing leads. Shape produced by lead_scoring.ScoreBreakdown.
    score_breakdown = Column(JSONType, nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    
    # Import tracking fields
    source_id = Column(String, nullable=True, index=True)  # External ID from source platform
    import_batch_id = Column(String, nullable=True, index=True)  # Batch ID for grouped imports
    extra_data = Column(JSONType, nullable=True)  # Additional source-specific data
    
    # Relationships
    tenant = relationship("Tenant", back_populates="leads")
    assigned_user = relationship("User", back_populates="assigned_leads", foreign_keys=[assigned_to])
    activities = relationship("Activity", back_populates="lead", cascade="all, delete-orphan")
    ai_conversations = relationship("AIConversation", back_populates="lead")
