from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SQLEnum, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from ..core.time_utils import utcnow
from ..database.base import Base


class TenantRole(str, enum.Enum):
    """User roles within a tenant."""
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


class User(Base):
    """User model matching the database schema."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=True, index=True)  # NULL for super admin
    
    # User Details
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    
    # Roles
    role = Column(String, nullable=False)  # Legacy: 'admin' or 'sales'
    tenant_role = Column(SQLEnum(TenantRole), default=TenantRole.MEMBER, nullable=True)  # Role within tenant
    
    # User Status
    is_active = Column(Boolean, default=True)
    is_email_verified = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="users")
    assigned_leads = relationship("Lead", back_populates="assigned_user", foreign_keys="Lead.assigned_to")
    activities = relationship("Activity", back_populates="user")
    ai_conversations = relationship("AIConversation", back_populates="user")
    ai_usage_logs = relationship("AIUsageLog", back_populates="user")
    
    @property
    def is_owner(self) -> bool:
        """Check if user is tenant owner."""
        return self.tenant_role == TenantRole.OWNER
    
    @property
    def is_admin(self) -> bool:
        """Check if user is tenant admin or owner."""
        return self.tenant_role in [TenantRole.OWNER, TenantRole.ADMIN]
    
    @property
    def can_manage_users(self) -> bool:
        """Check if user can manage other users."""
        return self.is_admin
