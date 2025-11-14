"""Create file_uploads table for secure uploads.

Revision ID: 20251109_08_file_uploads
Revises: 20251109_07_lesson_media
Create Date: 2025-11-09 18:35:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision = "20251109_08_file_uploads"
down_revision = "20251109_07_lesson_media"
branch_labels = None
depends_on = None

FILE_UPLOAD_STATUS_ENUM = sa.Enum(
    "pending",
    "clean",
    "infected",
    "failed",
    name="file_upload_status_enum",
)


def upgrade() -> None:
    bind = op.get_bind()

    FILE_UPLOAD_STATUS_ENUM.create(bind, checkfirst=True)

    op.create_table(
        "file_uploads",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "school_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("schools.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "uploaded_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=False),
        sa.Column("file_url", sa.String(length=500), nullable=False),
        sa.Column("file_type", sa.String(length=100), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("mime_type", sa.String(length=100)),
        sa.Column("entity_type", sa.String(length=100)),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True)),
        sa.Column("virus_scan_status", FILE_UPLOAD_STATUS_ENUM, nullable=False, server_default="pending"),
        sa.Column("virus_scan_at", sa.DateTime(timezone=True)),
        sa.Column("is_public", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("download_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("file_size_bytes > 0", name="ck_file_uploads_size_positive"),
        sa.CheckConstraint("file_size_bytes <= 52428800", name="ck_file_uploads_size_limit"),
    )

    op.create_index(
        "ix_file_uploads_school_entity",
        "file_uploads",
        ["school_id", "entity_type", "entity_id"],
        unique=False,
    )
    op.create_index(
        "ix_file_uploads_virus_status",
        "file_uploads",
        ["virus_scan_status"],
        unique=False,
    )

    enable_rls(bind)


def downgrade() -> None:
    bind = op.get_bind()

    disable_rls(bind)

    op.drop_index("ix_file_uploads_virus_status", table_name="file_uploads")
    op.drop_index("ix_file_uploads_school_entity", table_name="file_uploads")
    op.drop_table("file_uploads")

    FILE_UPLOAD_STATUS_ENUM.drop(bind, checkfirst=True)


def enable_rls(bind) -> None:
    bind.execute(text("ALTER TABLE file_uploads ENABLE ROW LEVEL SECURITY"))
    bind.execute(text("ALTER TABLE file_uploads FORCE ROW LEVEL SECURITY"))
    bind.execute(
        text(
            """
            CREATE POLICY file_uploads_tenant_isolation ON file_uploads
            USING (school_id::text = current_setting('solmaior.school_id', true))
            WITH CHECK (school_id::text = current_setting('solmaior.school_id', true));
            """
        )
    )


def disable_rls(bind) -> None:
    bind.execute(text("DROP POLICY IF EXISTS file_uploads_tenant_isolation ON file_uploads"))
    bind.execute(text("ALTER TABLE file_uploads DISABLE ROW LEVEL SECURITY"))
