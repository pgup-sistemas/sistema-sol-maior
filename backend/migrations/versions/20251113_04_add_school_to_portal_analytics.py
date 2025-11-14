"""Add school_id to portal analytics

Revision ID: 20251113_04_add_school_to_portal_analytics
Revises: 20251113_03_add_school_to_portal_leads
Create Date: 2025-11-13 12:10:00.000000

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "20251113_04_add_school_to_portal_analytics"
down_revision = "20251113_03_add_school_to_portal_leads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "portal_analytics",
        sa.Column("school_id", sa.String(length=36), nullable=True),
    )
    op.create_index(
        op.f("ix_portal_analytics_school_id"),
        "portal_analytics",
        ["school_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_portal_analytics_school_id"), table_name="portal_analytics")
    op.drop_column("portal_analytics", "school_id")
