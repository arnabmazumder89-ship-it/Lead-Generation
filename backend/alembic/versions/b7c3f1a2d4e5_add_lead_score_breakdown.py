"""add score_breakdown to leads and backfill

Revision ID: b7c3f1a2d4e5
Revises: 0faf8b34dda6
Create Date: 2026-07-24 10:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b7c3f1a2d4e5"
down_revision: Union[str, None] = "0faf8b34dda6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add the column, then backfill it through the real rubric.

    score_breakdown is written at insert time, so existing rows have no
    explanation behind their lead_score. Rather than reproduce the rubric in
    SQL (it reads nested extra_data and emits prose), the backfill runs the
    same Python scorer new inserts use, and re-syncs lead_score to match — so
    old and new leads share one scale and one explanation format.
    """
    op.add_column(
        "leads",
        sa.Column("score_breakdown", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )

    # Imported lazily: keeps the column-add usable even if the app package
    # can't import (e.g. running the DDL in isolation), and only the data step
    # depends on it.
    from app.services.lead_scoring import score_lead

    bind = op.get_bind()
    rows = bind.execute(
        sa.text(
            "SELECT id, name, email, phone, source, company_size, extra_data FROM leads"
        )
    ).mappings().all()

    for row in rows:
        breakdown = score_lead(
            {
                "name": row["name"],
                "email": row["email"],
                "phone": row["phone"],
                "source": row["source"],
                "company_size": row["company_size"],
                "extra_data": row["extra_data"] or {},
            }
        )
        bind.execute(
            sa.text(
                "UPDATE leads SET score_breakdown = :bd, lead_score = :score WHERE id = :id"
            ).bindparams(sa.bindparam("bd", type_=postgresql.JSONB(astext_type=sa.Text()))),
            {"bd": breakdown.as_dict(), "score": breakdown.overall, "id": row["id"]},
        )


def downgrade() -> None:
    op.drop_column("leads", "score_breakdown")
