from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SQLEnum, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from ..core.time_utils import utcnow
from ..database.base import Base
# One TenantRole, not two. Postgres derives the native ENUM type name from the
# class name, so a second class called TenantRole would bind this table's column
# to whichever type create_all() happened to emit first — silently, with no DDL
# error, until the two definitions drift apart.
from .user import TenantRole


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
    accepted_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    
    # Metadata
    invited_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    
    # Relationships
    tenant = relationship("Tenant")
    invited_by = relationship("User", foreign_keys=[invited_by_user_id])

    def __repr__(self):
        return f"<Invitation {self.email} to {self.tenant_id}>"

    @property
    def is_expired(self) -> bool:
        """Check if invitation has expired."""
        return utcnow() > self.expires_at

    @property
    def is_valid(self) -> bool:
        """Check if invitation is still valid."""
        return not self.accepted and not self.is_expired
