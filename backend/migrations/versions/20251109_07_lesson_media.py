"""Create lesson_media table for lesson assets.

Revision ID: 20251109_07_lesson_media
Revises: 20251109_06_attendance_table
Create Date: 2025-11-09 18:10:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision = "20251109_07_lesson_media"
down_revision = "20251109_05_lesson_status_fields"
branch_labels = None
depends_on = None

LESSON_MEDIA_TYPE_ENUM = sa.Enum(
    "video",
    "audio",
    "document",
    "image",
    name="lesson_media_type_enum",
)


def upgrade() -> None:
    bind = op.get_bind()

    LESSON_MEDIA_TYPE_ENUM.create(bind, checkfirst=True)

    op.create_table(
        "lesson_media",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column(
            "lesson_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("lessons.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("media_type", LESSON_MEDIA_TYPE_ENUM, nullable=False),
        sa.Column("file_url", sa.String(length=500)),
        sa.Column("external_url", sa.String(length=500)),
        sa.Column("duration_seconds", sa.Integer()),
        sa.Column("thumbnail_url", sa.String(length=500)),
        sa.Column(
            "uploaded_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("visible_to_students", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("download_allowed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("views_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_lesson_media_lesson_id", "lesson_media", ["lesson_id"], unique=False)

    enable_rls(bind)


def downgrade() -> None:
    bind = op.get_bind()

    disable_rls(bind)

    op.drop_index("ix_lesson_media_lesson_id", table_name="lesson_media")
    op.drop_table("lesson_media")

    LESSON_MEDIA_TYPE_ENUM.drop(bind, checkfirst=True)


def enable_rls(bind) -> None:
    bind.execute(text("ALTER TABLE lesson_media ENABLE ROW LEVEL SECURITY"))
    bind.execute(text("ALTER TABLE lesson_media FORCE ROW LEVEL SECURITY"))
    bind.execute(
        text(
            """
            CREATE POLICY lesson_media_tenant_isolation ON lesson_media
            USING (
                EXISTS (
                    SELECT 1 FROM lessons l
                    WHERE l.id = lesson_media.lesson_id
                    AND l.school_id::text = current_setting('solmaior.school_id', true)
                )
            )
            WITH CHECK (
                EXISTS (
                    SELECT 1 FROM lessons l
                    WHERE l.id = lesson_media.lesson_id
                    AND l.school_id::text = current_setting('solmaior.school_id', true)
                )
            );
            """
        )
    )


def disable_rls(bind) -> None:
    bind.execute(text("DROP POLICY IF EXISTS lesson_media_tenant_isolation ON lesson_media"))
    bind.execute(text("ALTER TABLE lesson_media DISABLE ROW LEVEL SECURITY"))
