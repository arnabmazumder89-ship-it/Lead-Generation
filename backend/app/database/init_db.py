from sqlalchemy.orm import Session
from ..core.security import get_password_hash
from ..models.user import User
from ..models.lead import Lead
from ..models.activity import Activity
from ..models.tenant import Tenant, SubscriptionPlan, SubscriptionStatus
from .base import Base
from .session import engine


def init_db(db: Session) -> None:
    """Initialize database with tables and seed data."""
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Check if default tenant exists
    default_tenant = db.query(Tenant).filter(Tenant.slug == "default").first()
    if not default_tenant:
        # Create default tenant
        default_tenant = Tenant(
            company_name="Default Organization",
            slug="default",
            subscription_plan=SubscriptionPlan.PRO,
            subscription_status=SubscriptionStatus.ACTIVE,
            max_leads=10000,
            max_users=50,
            ai_requests_limit=10000
        )
        db.add(default_tenant)
        db.commit()
        db.refresh(default_tenant)
    
    # Check if admin user exists
    admin = db.query(User).filter(User.email == "admin@example.com").first()
    if not admin:
        # Create default admin user
        admin = User(
            tenant_id=default_tenant.id,
            name="Admin User",
            email="admin@example.com",
            password_hash=get_password_hash("admin123"),
            role="admin",
            tenant_role="owner"
        )
        db.add(admin)
        
        # Create default sales user
        sales = User(
            tenant_id=default_tenant.id,
            name="Sales User",
            email="sales@example.com",
            password_hash=get_password_hash("sales123"),
            role="sales",
            tenant_role="member"
        )
        db.add(sales)
        
        db.commit()
    else:
        pass
