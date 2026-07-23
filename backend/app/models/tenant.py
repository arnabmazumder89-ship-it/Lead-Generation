from sqlalchemy import Column, Integer, String, DateTime, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from ..core.time_utils import utcnow
from ..database.base import Base
from ..database.types import JSONType


class SubscriptionPlan(str, enum.Enum):
    """Subscription plan tiers."""
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class SubscriptionStatus(str, enum.Enum):
    """Subscription status."""
    ACTIVE = "active"
    TRIALING = "trialing"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    UNPAID = "unpaid"


class Tenant(Base):
    """
    Multi-tenant organization model.
    Each tenant represents a company/organization using the platform.
    """
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, index=True)
    
    # Company Information
    company_name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)  # URL-friendly identifier
    domain = Column(String(255), nullable=True)  # Custom domain (optional)
    
    # Subscription & Billing
    subscription_plan = Column(SQLEnum(SubscriptionPlan), default=SubscriptionPlan.FREE, nullable=False)
    subscription_status = Column(SQLEnum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE, nullable=False)
    trial_ends_at = Column(DateTime(timezone=True), nullable=True)
    subscription_ends_at = Column(DateTime(timezone=True), nullable=True)
    
    # AI Usage Limits (based on plan)
    ai_requests_limit = Column(Integer, default=100)  # Per month
    ai_requests_used = Column(Integer, default=0)
    ai_requests_reset_at = Column(DateTime(timezone=True), default=utcnow)
    
    # Storage & Resource Limits
    storage_limit_mb = Column(Integer, default=1000)  # 1GB for free
    storage_used_mb = Column(Integer, default=0)
    max_users = Column(Integer, default=3)  # User seats
    max_leads = Column(Integer, default=1000)
    
    # Tenant Settings
    settings = Column(JSONType, default={})  # Custom settings per tenant
    features_enabled = Column(JSONType, default={})  # Feature flags
    
    # Tenant Status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)  # Soft delete
    
    # Contact Information
    billing_email = Column(String(255), nullable=True)
    support_email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    
    # Address
    address_line1 = Column(String(255), nullable=True)
    address_line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=True)
    
    # Relationships
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    leads = relationship("Lead", back_populates="tenant", cascade="all, delete-orphan")
    ai_conversations = relationship("AIConversation", back_populates="tenant", cascade="all, delete-orphan")
    ai_usage_logs = relationship("AIUsageLog", back_populates="tenant", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Tenant {self.company_name} ({self.subscription_plan})>"

    @property
    def ai_requests_remaining(self) -> int:
        """Get remaining AI requests for current period."""
        return max(0, self.ai_requests_limit - self.ai_requests_used)

    @property
    def is_ai_quota_exceeded(self) -> bool:
        """Check if AI quota is exceeded."""
        return self.ai_requests_used >= self.ai_requests_limit

    @property
    def storage_remaining_mb(self) -> int:
        """Get remaining storage in MB."""
        return max(0, self.storage_limit_mb - self.storage_used_mb)

    def can_add_user(self, current_user_count: int) -> bool:
        """Check if tenant can add more users."""
        return current_user_count < self.max_users

    def can_add_lead(self, current_lead_count: int) -> bool:
        """Check if tenant can add more leads."""
        return current_lead_count < self.max_leads

    def reset_ai_usage(self):
        """Reset monthly AI usage counter."""
        self.ai_requests_used = 0
        self.ai_requests_reset_at = utcnow()

    def upgrade_plan(self, new_plan: SubscriptionPlan):
        """Upgrade subscription plan and adjust limits."""
        self.subscription_plan = new_plan
        
        # Set limits based on plan
        if new_plan == SubscriptionPlan.FREE:
            self.ai_requests_limit = 100
            self.storage_limit_mb = 1000
            self.max_users = 3
            self.max_leads = 1000
        elif new_plan == SubscriptionPlan.PRO:
            self.ai_requests_limit = 5000
            self.storage_limit_mb = 10000  # 10GB
            self.max_users = 10
            self.max_leads = 10000
        elif new_plan == SubscriptionPlan.ENTERPRISE:
            self.ai_requests_limit = 50000
            self.storage_limit_mb = 100000  # 100GB
            self.max_users = 100
            self.max_leads = 100000
