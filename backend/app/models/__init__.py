"""Model registry.

Importing this package registers every table on ``Base.metadata``. Anything
that calls ``Base.metadata.create_all()`` must import it first, otherwise it
silently creates only the subset of tables that happen to have been imported
already — which is how a schema ends up half-built.
"""
from .tenant import Tenant, SubscriptionPlan, SubscriptionStatus
from .user import User, TenantRole
from .lead import Lead, LeadStatus
from .activity import Activity, ActivityType
from .ai_conversation import AIConversation, AIUsageLog, AIConversationType
from .scraper import Scraper, ScraperRun
from .user_tenant_role import UserTenantInvitation

__all__ = [
    "Tenant",
    "SubscriptionPlan",
    "SubscriptionStatus",
    "User",
    "TenantRole",
    "Lead",
    "LeadStatus",
    "Activity",
    "ActivityType",
    "AIConversation",
    "AIUsageLog",
    "AIConversationType",
    "Scraper",
    "ScraperRun",
    "UserTenantInvitation",
]
