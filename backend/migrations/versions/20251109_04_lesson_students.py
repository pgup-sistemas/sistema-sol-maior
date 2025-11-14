"""Add lesson_students table and enrollment status enum.

Revision ID: 20251109_04_lesson_students
Revises: 20251109_03_schedule_models
Create Date: 2025-11-09 16:55:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "20251109_04_lesson_students"
down_revision = "20251109_03_schedule_models"
branch_labels = None
depends_on = None

LESSON_STUDENT_STATUS_ENUM = sa.Enum(
    "enrolled",
    "waitlist",
    "dropped",
    name="lesson_student_status_enum",
)


def upgrade() -> None:
    bind = op.get_bind()
    LESSON_STUDENT_STATUS_ENUM.create(bind, checkfirst=True)

    op.create_table(
        "lesson_students",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "lesson_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("lessons.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "enrollment_status",
            LESSON_STUDENT_STATUS_ENUM,
            nullable=False,
            server_default="enrolled",
        ),
        sa.Column("enrolled_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("dropped_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("lesson_id", "student_id", name="uq_lesson_student_unique"),
    )
    op.create_index("ix_lesson_students_lesson_id", "lesson_students", ["lesson_id"], unique=False)
    op.create_index("ix_lesson_students_student_id", "lesson_students", ["student_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()

    op.drop_index("ix_lesson_students_student_id", table_name="lesson_students")
    op.drop_index("ix_lesson_students_lesson_id", table_name="lesson_students")
    op.drop_table("lesson_students")

    LESSON_STUDENT_STATUS_ENUM.drop(bind, checkfirst=True)
