from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SQLEnum, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from ..database.session import Base


class TenantRole(str, enum.Enum):
    """User roles within a tenant."""
    OWNER = "owner"  # Full control, billing access
    ADMIN = "admin"  # Can manage users and settings
    MEMBER = "member"  # Regular user, can use features
    VIEWER = "viewer"  # Read-only access


class UserTenantInvitation(Base):
    """
    Pending invitations for users to join tenants.
    """
    __tablename__ = "user_tenant_invitations"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Invitation Details
    email = Column(String(255), nullable=False, index=True)
    role = Column(SQLEnum(TenantRole), default=TenantRole.MEMBER, nullable=False)
    invitation_token = Column(String(255), unique=True, nullable=False, index=True)
    
    # Status
    accepted = Column(Boolean, default=False)
    accepted_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=False)
    
    # Metadata
    invited_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    tenant = relationship("Tenant")
    invited_by = relationship("User", foreign_keys=[invited_by_user_id])

    def __repr__(self):
        return f"<Invitation {self.email} to {self.tenant_id}>"

    @property
    def is_expired(self) -> bool:
        """Check if invitation has expired."""
        return datetime.utcnow() > self.expires_at

    @property
    def is_valid(self) -> bool:
        """Check if invitation is still valid."""
        return not self.accepted and not self.is_expired
