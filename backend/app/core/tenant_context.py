from fastapi import Request, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from ..models.user import User
from ..models.tenant import Tenant
from .time_utils import utcnow


class TenantContext:
    """
    Tenant context for the current request.
    Stores tenant information for use throughout the request lifecycle.
    """
    def __init__(self, tenant: Optional[Tenant] = None, user: Optional[User] = None):
        self.tenant = tenant
        self.user = user
    
    @property
    def tenant_id(self) -> Optional[int]:
        """Get current tenant ID."""
        return self.tenant.id if self.tenant else None
    
    @property
    def can_use_ai(self) -> bool:
        """Check if tenant can use AI features."""
        if not self.tenant:
            return False
        return not self.tenant.is_ai_quota_exceeded and self.tenant.is_active
    
    @property
    def ai_requests_remaining(self) -> int:
        """Get remaining AI requests."""
        return self.tenant.ai_requests_remaining if self.tenant else 0


# Global tenant context for current request
_tenant_context: Optional[TenantContext] = None


def get_tenant_context() -> TenantContext:
    """Get the current tenant context."""
    global _tenant_context
    if _tenant_context is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Tenant context not initialized"
        )
    return _tenant_context


def set_tenant_context(tenant: Optional[Tenant], user: Optional[User]):
    """Set the tenant context for the current request."""
    global _tenant_context
    _tenant_context = TenantContext(tenant=tenant, user=user)


def clear_tenant_context():
    """Clear the tenant context."""
    global _tenant_context
    _tenant_context = None


async def tenant_middleware(request: Request, call_next):
    """
    Middleware to extract and set tenant context for each request.
    Tenant is identified from:
    1. Subdomain (e.g., acme.yourapp.com)
    2. Custom domain (e.g., crm.acme.com)
    3. Header (X-Tenant-Slug)
    4. User's tenant_id from JWT token
    """
    try:
        # Extract tenant identifier
        tenant_slug = None
        
        # Method 1: From subdomain
        host = request.headers.get("host", "")
        if "." in host and not host.startswith("localhost"):
            subdomain = host.split(".")[0]
            if subdomain and subdomain not in ["www", "api", "app"]:
                tenant_slug = subdomain
        
        # Method 2: From custom header
        if not tenant_slug:
            tenant_slug = request.headers.get("X-Tenant-Slug")
        
        # Method 3: From authenticated user (set by auth middleware)
        user = getattr(request.state, "user", None)
        
        # Get tenant from database
        from ..database.session import SessionLocal
        db = SessionLocal()
        try:
            tenant = None
            
            if tenant_slug:
                tenant = db.query(Tenant).filter(
                    Tenant.slug == tenant_slug,
                    Tenant.is_active == True
                ).first()
            elif user and hasattr(user, "tenant_id") and user.tenant_id:
                tenant = db.query(Tenant).filter(
                    Tenant.id == user.tenant_id,
                    Tenant.is_active == True
                ).first()
            
            # Set tenant context
            set_tenant_context(tenant=tenant, user=user)
            
            # Store in request state for easy access
            request.state.tenant = tenant
            request.state.tenant_context = get_tenant_context()
            
        finally:
            db.close()
        
        # Process request
        response = await call_next(request)
        
        # Clear context after request
        clear_tenant_context()
        
        return response
        
    except Exception as e:
        clear_tenant_context()
        raise e


def require_tenant():
    """
    Dependency to require a valid tenant for an endpoint.
    Use as: current_tenant: Tenant = Depends(require_tenant)
    """
    from fastapi import Depends, HTTPException, status
    from ..core.dependencies import get_current_user
    
    def _require_tenant(current_user: User = Depends(get_current_user)) -> Tenant:
        """Get current tenant or raise exception."""
        if not current_user.tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User not associated with any tenant"
            )
        
        if not current_user.tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tenant not found"
            )
        
        if not current_user.tenant.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tenant is not active"
            )
        
        return current_user.tenant
    
    return _require_tenant


def require_tenant_admin():
    """
    Dependency to require tenant admin privileges.
    """
    from fastapi import Depends, HTTPException, status
    from ..core.dependencies import get_current_user
    
    def _require_admin(current_user: User = Depends(get_current_user)) -> User:
        """Check if user has admin privileges."""
        if not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin privileges required"
            )
        return current_user
    
    return _require_admin


def require_tenant_owner():
    """
    Dependency to require tenant owner privileges.
    """
    from fastapi import Depends, HTTPException, status
    from ..core.dependencies import get_current_user
    
    def _require_owner(current_user: User = Depends(get_current_user)) -> User:
        """Check if user is tenant owner."""
        if not current_user.is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Owner privileges required"
            )
        return current_user
    
    return _require_owner


def check_ai_quota():
    """
    Dependency to check AI quota before allowing AI operations.
    """
    from fastapi import Depends, HTTPException, status
    
    def _check_quota(tenant: Tenant = Depends(require_tenant())) -> Tenant:
        """Check if tenant has AI quota remaining."""
        if tenant.is_ai_quota_exceeded:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"AI quota exceeded. Limit: {tenant.ai_requests_limit}/month. Upgrade your plan for more."
            )
        return tenant
    
    return _check_quota


def increment_ai_usage(db: Session, tenant: Tenant, tokens_used: int = 1):
    """
    Increment AI usage counter for tenant.
    Should be called after each successful AI request.
    """
    from datetime import datetime, timedelta
    
    # Check if usage counter needs reset (monthly)
    if tenant.ai_requests_reset_at:
        next_reset = tenant.ai_requests_reset_at + timedelta(days=30)
        if utcnow() > next_reset:
            tenant.reset_ai_usage()
    
    # Increment usage
    tenant.ai_requests_used += 1
    db.commit()
