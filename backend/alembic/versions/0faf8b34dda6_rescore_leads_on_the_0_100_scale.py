"""rescore leads on the 0-100 scale

Revision ID: 0faf8b34dda6
Revises: a82fd58597fa
Create Date: 2026-07-23 20:29:42.186176

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0faf8b34dda6'
down_revision: Union[str, None] = 'a82fd58597fa'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Source weights must match LeadService.SOURCE_SCORES. Written out as SQL so
# the migration reproduces the same result years from now, even if the Python
# weights move again.
SOURCE_CASE = """
    CASE lower(source)
        WHEN 'apollo' THEN 50
        WHEN 'linkedin' THEN 50
        WHEN 'upwork' THEN 50
        WHEN 'ai_search' THEN 50
        WHEN 'automation_audit' THEN 40
        WHEN 'crm_audit' THEN 40
        WHEN 'sales_followups_landing' THEN 40
        WHEN 'crm_cleanup_landing' THEN 40
        WHEN 'demo_booking' THEN 40
        WHEN 'referral' THEN 35
        WHEN 'social_media' THEN 25
        WHEN 'email_campaign' THEN 25
        WHEN 'website' THEN 20
        WHEN 'web_scraper' THEN 20
        ELSE 10
    END
"""

SIZE_CASE = """
    CASE
        WHEN company_size IS NULL THEN 0
        WHEN company_size > 500 THEN 50
        WHEN company_size > 200 THEN 40
        WHEN company_size > 50 THEN 30
        WHEN company_size > 10 THEN 20
        WHEN company_size > 5 THEN 10
        ELSE 0
    END
"""


def upgrade() -> None:
    """Recompute every lead_score on the new 0-100 scale.

    lead_score is persisted at insert time, so without this pre-existing rows
    keep values from the old scale (which capped at 70) while new rows use the
    new one. They then sit in the same tier meter and the same score-range
    histogram, which is meaningless.
    """
    op.execute(
        f"UPDATE leads SET lead_score = LEAST(100, ({SOURCE_CASE}) + ({SIZE_CASE}))"
    )


def downgrade() -> None:
    """Restore the previous weights (which topped out at 70)."""
    old_source = """
        CASE lower(source)
            WHEN 'apollo' THEN 40
            WHEN 'linkedin' THEN 40
            WHEN 'upwork' THEN 40
            WHEN 'ai_search' THEN 40
            WHEN 'sales_followups_landing' THEN 30
            WHEN 'automation_audit' THEN 30
            WHEN 'crm_cleanup_landing' THEN 30
            WHEN 'crm_audit' THEN 30
            WHEN 'social_media' THEN 15
            WHEN 'email_campaign' THEN 15
            WHEN 'referral' THEN 25
            WHEN 'website' THEN 10
            ELSE 0
        END
    """
    old_size = """
        CASE
            WHEN company_size IS NULL THEN 0
            WHEN company_size > 50 THEN 30
            WHEN company_size > 10 THEN 20
            WHEN company_size > 5 THEN 10
            ELSE 0
        END
    """
    op.execute(f"UPDATE leads SET lead_score = ({old_source}) + ({old_size})")
