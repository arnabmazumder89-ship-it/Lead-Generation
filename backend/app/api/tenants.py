from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta
import secrets
import re

from ..database.session import get_db
from ..models.user import User, TenantRole
from ..models.tenant import Tenant, SubscriptionPlan, SubscriptionStatus
from ..models.user_tenant_role import UserTenantInvitation
from ..core.dependencies import get_current_user
from ..core.tenant_context import require_tenant, require_tenant_admin, require_tenant_owner
from ..core.time_utils import utcnow

router = APIRouter(prefix="/tenants", tags=["tenants"])


# ========== Schemas ==========

class TenantCreate(BaseModel):
    """Schema for creating a new tenant."""
    company_name: str
    slug: str
    billing_email: EmailStr
    subscription_plan: SubscriptionPlan = SubscriptionPlan.FREE


class TenantUpdate(BaseModel):
    """Schema for updating tenant information."""
    company_name: str | None = None
    billing_email: EmailStr | None = None
    support_email: EmailStr | None = None
    phone: str | None = None
    address_line1: str | None = None
    address_line2: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    postal_code: str | None = None


class TenantResponse(BaseModel):
    """Schema for tenant response."""
    id: int
    company_name: str
    slug: str
    subscription_plan: SubscriptionPlan
    subscription_status: SubscriptionStatus
    ai_requests_limit: int
    ai_requests_used: int
    ai_requests_remaining: int
    storage_limit_mb: int
    max_users: int
    max_leads: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class InviteUserRequest(BaseModel):
    """Schema for inviting a user to tenant."""
    email: EmailStr
    role: TenantRole = TenantRole.MEMBER


class InvitationResponse(BaseModel):
    """Schema for invitation response."""
    id: int
    email: str
    role: TenantRole
    invitation_token: str
    expires_at: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True


class UpgradePlanRequest(BaseModel):
    """Schema for upgrading subscription plan."""
    new_plan: SubscriptionPlan


class TenantUsageStats(BaseModel):
    """Tenant usage statistics."""
    ai_requests_used: int
    ai_requests_limit: int
    ai_requests_remaining: int
    storage_used_mb: int
    storage_limit_mb: int
    total_users: int
    max_users: int
    total_leads: int
    max_leads: int
    plan: SubscriptionPlan


# ========== Endpoints ==========

@router.post("/", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    tenant_data: TenantCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new tenant (organization).
    Current user becomes the owner.
    """
    # Validate slug format
    if not re.match(r'^[a-z0-9-]+$', tenant_data.slug):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Slug must contain only lowercase letters, numbers, and hyphens"
        )
    
    # Check if slug is already taken
    existing = db.query(Tenant).filter(Tenant.slug == tenant_data.slug).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Slug already taken"
        )
    
    # Check if user already has a tenant
    if current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already belongs to a tenant"
        )
    
    # Create tenant
    tenant = Tenant(
        company_name=tenant_data.company_name,
        slug=tenant_data.slug,
        billing_email=tenant_data.billing_email,
        subscription_plan=tenant_data.subscription_plan,
        subscription_status=SubscriptionStatus.TRIALING,
        trial_ends_at=utcnow() + timedelta(days=14)  # 14-day trial
    )
    
    # Set limits based on plan
    tenant.upgrade_plan(tenant_data.subscription_plan)
    
    db.add(tenant)
    db.flush()  # Get tenant ID
    
    # Assign user to tenant as owner
    current_user.tenant_id = tenant.id
    current_user.tenant_role = TenantRole.OWNER
    
    db.commit()
    db.refresh(tenant)
    
    return tenant


@router.get("/current", response_model=TenantResponse)
async def get_current_tenant(
    tenant: Tenant = Depends(require_tenant())
):
    """Get current user's tenant information."""
    return tenant


@router.patch("/current", response_model=TenantResponse)
async def update_current_tenant(
    update_data: TenantUpdate,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant()),
    current_user: User = Depends(require_tenant_admin())
):
    """
    Update current tenant information.
    Requires admin privileges.
    """
    # Update fields
    for field, value in update_data.dict(exclude_unset=True).items():
        setattr(tenant, field, value)
    
    tenant.updated_at = utcnow()
    db.commit()
    db.refresh(tenant)
    
    return tenant


@router.get("/usage", response_model=TenantUsageStats)
async def get_tenant_usage(
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant())
):
    """Get current tenant usage statistics."""
    # Count users
    total_users = db.query(User).filter(User.tenant_id == tenant.id).count()
    
    # Count leads
    from ..models.lead import Lead
    total_leads = db.query(Lead).filter(Lead.tenant_id == tenant.id).count()
    
    return TenantUsageStats(
        ai_requests_used=tenant.ai_requests_used,
        ai_requests_limit=tenant.ai_requests_limit,
        ai_requests_remaining=tenant.ai_requests_remaining,
        storage_used_mb=tenant.storage_used_mb,
        storage_limit_mb=tenant.storage_limit_mb,
        total_users=total_users,
        max_users=tenant.max_users,
        total_leads=total_leads,
        max_leads=tenant.max_leads,
        plan=tenant.subscription_plan
    )


@router.post("/invite", response_model=InvitationResponse)
async def invite_user_to_tenant(
    invite_data: InviteUserRequest,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant()),
    current_user: User = Depends(require_tenant_admin())
):
    """
    Invite a user to join the tenant.
    Requires admin privileges.
    """
    # Check if user limit reached
    user_count = db.query(User).filter(User.tenant_id == tenant.id).count()
    if not tenant.can_add_user(user_count):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"User limit reached ({tenant.max_users}). Upgrade your plan."
        )
    
    # Check if user already exists in tenant
    existing_user = db.query(User).filter(
        User.email == invite_data.email,
        User.tenant_id == tenant.id
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already in tenant"
        )
    
    # Check for pending invitation
    pending_invite = db.query(UserTenantInvitation).filter(
        UserTenantInvitation.email == invite_data.email,
        UserTenantInvitation.tenant_id == tenant.id,
        UserTenantInvitation.accepted == False
    ).first()
    
    if pending_invite and pending_invite.is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invitation already sent"
        )
    
    # Create invitation
    invitation = UserTenantInvitation(
        tenant_id=tenant.id,
        email=invite_data.email,
        role=invite_data.role,
        invitation_token=secrets.token_urlsafe(32),
        invited_by_user_id=current_user.id,
        expires_at=utcnow() + timedelta(days=7)
    )
    
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    
    return invitation


@router.post("/upgrade", response_model=TenantResponse)
async def upgrade_subscription_plan(
    upgrade_data: UpgradePlanRequest,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant()),
    current_user: User = Depends(require_tenant_owner())
):
    """
    Upgrade tenant subscription plan.
    Requires owner privileges.
    """
    # Validate upgrade path
    current_plan = tenant.subscription_plan
    new_plan = upgrade_data.new_plan
    
    plan_hierarchy = {
        SubscriptionPlan.FREE: 0,
        SubscriptionPlan.PRO: 1,
        SubscriptionPlan.ENTERPRISE: 2
    }
    
    if plan_hierarchy[new_plan] <= plan_hierarchy[current_plan]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only upgrade to higher plans. Contact support for downgrades."
        )
    
    # Upgrade plan
    tenant.upgrade_plan(new_plan)
    tenant.subscription_status = SubscriptionStatus.ACTIVE
    tenant.updated_at = utcnow()
    
    db.commit()
    db.refresh(tenant)
    
    return tenant


@router.get("/members", response_model=List[dict])
async def list_tenant_members(
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant())
):
    """List all members of the current tenant."""
    users = db.query(User).filter(User.tenant_id == tenant.id).all()
    
    return [
        {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.tenant_role.value if user.tenant_role else "member",
            "is_active": user.is_active,
            "created_at": user.created_at
        }
        for user in users
    ]


@router.delete("/members/{user_id}")
async def remove_tenant_member(
    user_id: int,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant()),
    current_user: User = Depends(require_tenant_admin())
):
    """
    Remove a member from the tenant.
    Requires admin privileges. Cannot remove owner.
    """
    # Get user
    user = db.query(User).filter(
        User.id == user_id,
        User.tenant_id == tenant.id
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Cannot remove owner
    if user.tenant_role == TenantRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot remove tenant owner"
        )
    
    # Cannot remove self
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove yourself"
        )
    
    # Remove user from tenant
    user.tenant_id = None
    user.tenant_role = None
    user.is_active = False
    
    db.commit()
    
    return {"message": "User removed from tenant"}
