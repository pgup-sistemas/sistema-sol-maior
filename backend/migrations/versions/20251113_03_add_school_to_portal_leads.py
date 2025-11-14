"""Add school_id to portal lead tables

Revision ID: 20251113_03_add_school_to_portal_leads
Revises: 20251113_02_add_school_to_portal_settings
Create Date: 2025-11-13 12:05:00.000000

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "20251113_03_add_school_to_portal_leads"
down_revision = "20251113_02_add_school_to_portal_settings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "trial_lesson_requests",
        sa.Column("school_id", sa.String(length=36), nullable=True),
    )
    op.create_index(
        op.f("ix_trial_lesson_requests_school_id"),
        "trial_lesson_requests",
        ["school_id"],
        unique=False,
    )

    op.add_column(
        "contact_requests",
        sa.Column("school_id", sa.String(length=36), nullable=True),
    )
    op.create_index(
        op.f("ix_contact_requests_school_id"),
        "contact_requests",
        ["school_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_contact_requests_school_id"), table_name="contact_requests")
    op.drop_column("contact_requests", "school_id")

    op.drop_index(op.f("ix_trial_lesson_requests_school_id"), table_name="trial_lesson_requests")
    op.drop_column("trial_lesson_requests", "school_id")

