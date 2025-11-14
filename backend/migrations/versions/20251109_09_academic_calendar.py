"""Create academic_calendar table with RLS.

Revision ID: 20251109_09_academic_calendar
Revises: 20251109_08_file_uploads
Create Date: 2025-11-09 19:12:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision = "20251109_09_academic_calendar"
down_revision = "20251109_08_file_uploads"
branch_labels = None
depends_on = None

ACADEMIC_CALENDAR_TYPE_ENUM = sa.Enum(
    "holiday",
    "break",
    "recital_period",
    "enrollment_period",
    "exam_period",
    "event",
    name="academic_calendar_type_enum",
)

ACADEMIC_CALENDAR_RECURRENCE_ENUM = sa.Enum(
    "yearly",
    "monthly",
    "weekly",
    name="academic_calendar_recurrence_enum",
)


def upgrade() -> None:
    bind = op.get_bind()

    ACADEMIC_CALENDAR_TYPE_ENUM.create(bind, checkfirst=True)
    ACADEMIC_CALENDAR_RECURRENCE_ENUM.create(bind, checkfirst=True)

    op.create_table(
        "academic_calendar",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "school_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("schools.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("type", ACADEMIC_CALENDAR_TYPE_ENUM, nullable=False),
        sa.Column("blocks_scheduling", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_recurring", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("recurrence_pattern", ACADEMIC_CALENDAR_RECURRENCE_ENUM),
        sa.Column("color_hex", sa.String(length=7), nullable=False, server_default="#3B82F6"),
        sa.Column(
            "created_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("end_date >= start_date", name="ck_academic_calendar_date_range"),
    )

    op.create_index(
        "ix_academic_calendar_school_dates",
        "academic_calendar",
        ["school_id", "start_date", "end_date"],
        unique=False,
    )

    enable_rls(bind)


def downgrade() -> None:
    bind = op.get_bind()

    disable_rls(bind)

    op.drop_index("ix_academic_calendar_school_dates", table_name="academic_calendar")
    op.drop_table("academic_calendar")

    ACADEMIC_CALENDAR_RECURRENCE_ENUM.drop(bind, checkfirst=True)
    ACADEMIC_CALENDAR_TYPE_ENUM.drop(bind, checkfirst=True)


def enable_rls(bind) -> None:
    bind.execute(text("ALTER TABLE academic_calendar ENABLE ROW LEVEL SECURITY"))
    bind.execute(text("ALTER TABLE academic_calendar FORCE ROW LEVEL SECURITY"))
    bind.execute(
        text(
            """
            CREATE POLICY academic_calendar_tenant_isolation ON academic_calendar
            USING (school_id::text = current_setting('solmaior.school_id', true))
            WITH CHECK (school_id::text = current_setting('solmaior.school_id', true));
            """
        )
    )


def disable_rls(bind) -> None:
    bind.execute(text("DROP POLICY IF EXISTS academic_calendar_tenant_isolation ON academic_calendar"))
    bind.execute(text("ALTER TABLE academic_calendar DISABLE ROW LEVEL SECURITY"))
