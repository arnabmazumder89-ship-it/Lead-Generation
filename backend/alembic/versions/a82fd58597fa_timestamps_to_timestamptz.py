"""timestamps to timestamptz

Convert every timestamp column from `TIMESTAMP WITHOUT TIME ZONE` to
`TIMESTAMP WITH TIME ZONE`.

The existing values were written by `datetime.utcnow()`, so they hold UTC but
carry nothing that says so. The `USING ... AT TIME ZONE 'UTC'` clause is the
load-bearing part: it tells Postgres to read each stored value AS UTC. Without
it, Postgres reinterprets them in the session's TimeZone, which silently shifts
every historical timestamp by the server's offset.

Revision ID: a82fd58597fa
Revises: 59b49fdae237
Create Date: 2026-07-23 11:22:24.056123

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a82fd58597fa'
down_revision: Union[str, None] = '59b49fdae237'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# (table, column) for every DateTime column in the models.
TIMESTAMP_COLUMNS = [
    ("activities", "created_at"),
    ("ai_conversations", "created_at"),
    ("ai_conversations", "updated_at"),
    ("ai_conversations", "last_message_at"),
    ("ai_usage_logs", "created_at"),
    ("leads", "created_at"),
    ("scraper_runs", "started_at"),
    ("scraper_runs", "completed_at"),
    ("scraper_runs", "created_at"),
    ("scrapers", "last_run"),
    ("scrapers", "next_run"),
    ("scrapers", "created_at"),
    ("scrapers", "updated_at"),
    ("tenants", "trial_ends_at"),
    ("tenants", "subscription_ends_at"),
    ("tenants", "ai_requests_reset_at"),
    ("tenants", "created_at"),
    ("tenants", "updated_at"),
    ("tenants", "deleted_at"),
    ("user_tenant_invitations", "accepted_at"),
    ("user_tenant_invitations", "expires_at"),
    ("user_tenant_invitations", "created_at"),
    ("users", "created_at"),
    ("users", "last_login_at"),
]


def upgrade() -> None:
    for table, column in TIMESTAMP_COLUMNS:
        op.execute(
            f'ALTER TABLE {table} ALTER COLUMN {column} '
            f'TYPE TIMESTAMP WITH TIME ZONE '
            f'USING {column} AT TIME ZONE \'UTC\''
        )


def downgrade() -> None:
    # Convert back to naive UTC, mirroring what the old code wrote, so a
    # downgrade doesn't leave local-time values behind.
    for table, column in TIMESTAMP_COLUMNS:
        op.execute(
            f'ALTER TABLE {table} ALTER COLUMN {column} '
            f'TYPE TIMESTAMP WITHOUT TIME ZONE '
            f'USING {column} AT TIME ZONE \'UTC\''
        )
