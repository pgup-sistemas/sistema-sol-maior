"""Add school_id to portal settings

Revision ID: 20251113_02_add_school_to_portal_settings
Revises: bdcc148b7fc1_add_public_content_tables
Create Date: 2025-11-13 12:00:00.000000

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "20251113_02_add_school_to_portal_settings"
down_revision = "bdcc148b7fc1_add_public_content_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "portal_settings",
        sa.Column("school_id", sa.String(length=36), nullable=True),
    )
    op.create_index(
        op.f("ix_portal_settings_school_id"),
        "portal_settings",
        ["school_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_portal_settings_school_id"), table_name="portal_settings")
    op.drop_column("portal_settings", "school_id")

