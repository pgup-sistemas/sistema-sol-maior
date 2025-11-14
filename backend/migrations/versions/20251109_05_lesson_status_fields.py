"""Add status timestamps to lessons.

Revision ID: 20251109_05_lesson_status_fields
Revises: 20251109_04_lesson_students
Create Date: 2025-11-09 17:40:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "20251109_05_lesson_status_fields"
down_revision = "20251109_04_lesson_students"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("lessons", sa.Column("confirmed_at", sa.DateTime(timezone=True)))
    op.add_column("lessons", sa.Column("completed_at", sa.DateTime(timezone=True)))
    op.add_column("lessons", sa.Column("rescheduled_at", sa.DateTime(timezone=True)))
    op.add_column(
        "lessons",
        sa.Column(
            "status_changed_by_id",
            postgresql.UUID(as_uuid=True),
        ),
    )
    op.create_foreign_key(
        "fk_lessons_status_changed_by",
        "lessons",
        "users",
        ["status_changed_by_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_lessons_status_changed_by", "lessons", type_="foreignkey")
    op.drop_column("lessons", "status_changed_by_id")
    op.drop_column("lessons", "rescheduled_at")
    op.drop_column("lessons", "completed_at")
    op.drop_column("lessons", "confirmed_at")
