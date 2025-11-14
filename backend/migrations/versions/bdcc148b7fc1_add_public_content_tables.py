
"""add public content tables

Revision ID: bdcc148b7fc1
Revises: 20251111_04_performance_indexes
Create Date: 2025-11-12 12:01:44.296795

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

PUBLIC_CONTENT_STATUS = sa.Enum(
    "draft",
    "pending_review",
    "published",
    "archived",
    name="publiccontentstatus",
)

PUBLIC_CONTENT_TYPE = sa.Enum(
    "banner",
    "course_highlight",
    "testimonial",
    "news",
    "event",
    "library_item",
    name="publiccontenttype",
)

PUBLIC_CONTENT_CHANGE_TYPE = sa.Enum(
    "create",
    "update",
    "delete",
    "rollback",
    name="publiccontentchangetype",
)


# revision identifiers, used by Alembic.
revision = 'bdcc148b7fc1'
down_revision = '20251111_04_performance_indexes'
branch_labels = None
depends_on = None


def upgrade():
    # Create enums (PostgreSQL)
    op.execute("CREATE TYPE publiccontentstatus AS ENUM ('draft', 'pending_review', 'published', 'archived')")
    op.execute("CREATE TYPE publiccontenttype AS ENUM ('banner', 'course_highlight', 'testimonial', 'news', 'event', 'library_item')")
    op.execute("CREATE TYPE publiccontentchangetype AS ENUM ('create', 'update', 'delete', 'rollback')")

    op.create_table(
        'public_banners',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE')),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('subtitle', sa.Text()),
        sa.Column('cta_text', sa.String(length=150)),
        sa.Column('cta_url', sa.String(length=500)),
        sa.Column('background_image_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('file_uploads.id')),
        sa.Column('status', sa.Enum(name='publiccontentstatus'), nullable=False, server_default='draft'),
        sa.Column('published_at', sa.DateTime(timezone=True)),
        sa.Column('created_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('updated_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_public_banners_school_status', 'public_banners', ['school_id', 'status'], unique=False)

    op.create_table(
        'public_course_highlights',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE')),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id', ondelete='SET NULL')),
        sa.Column('headline', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('media_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('file_uploads.id')),
        sa.Column('status', sa.Enum(name='publiccontentstatus'), nullable=False, server_default='draft'),
        sa.Column('published_at', sa.DateTime(timezone=True)),
        sa.Column('created_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('updated_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_public_course_highlights_school_order', 'public_course_highlights', ['school_id', 'display_order'], unique=False)

    op.create_table(
        'public_testimonials',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE')),
        sa.Column('source_type', sa.String(length=50), nullable=False, server_default='custom'),
        sa.Column('source_name', sa.String(length=255), nullable=False),
        sa.Column('source_role', sa.String(length=100)),
        sa.Column('quote', sa.Text(), nullable=False),
        sa.Column('rating', sa.Integer()),
        sa.Column('avatar_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('file_uploads.id')),
        sa.Column('is_featured', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('status', sa.Enum(name='publiccontentstatus'), nullable=False, server_default='draft'),
        sa.Column('published_at', sa.DateTime(timezone=True)),
        sa.Column('created_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('updated_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_public_testimonials_school_status', 'public_testimonials', ['school_id', 'status'], unique=False)

    op.create_table(
        'public_news',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE')),
        sa.Column('slug', sa.String(length=255), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('summary', sa.Text()),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('reading_time_minutes', sa.Integer()),
        sa.Column('cover_image_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('file_uploads.id')),
        sa.Column('tags', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column('status', sa.Enum(name='publiccontentstatus'), nullable=False, server_default='draft'),
        sa.Column('published_at', sa.DateTime(timezone=True)),
        sa.Column('created_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('updated_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_public_news_school_status', 'public_news', ['school_id', 'status'], unique=False)
    op.create_unique_constraint('uq_public_news_school_slug', 'public_news', ['school_id', 'slug'])

    op.create_table(
        'public_events_content',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE')),
        sa.Column('recital_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('recitals.id', ondelete='SET NULL')),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('slug', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('start_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('end_at', sa.DateTime(timezone=True)),
        sa.Column('location', sa.String(length=255)),
        sa.Column('registration_url', sa.String(length=500)),
        sa.Column('ticket_price', sa.Numeric(10, 2)),
        sa.Column('status', sa.Enum(name='publiccontentstatus'), nullable=False, server_default='draft'),
        sa.Column('published_at', sa.DateTime(timezone=True)),
        sa.Column('created_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('updated_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_public_events_content_school_start', 'public_events_content', ['school_id', 'start_at'], unique=False)
    op.create_unique_constraint('uq_public_events_school_slug', 'public_events_content', ['school_id', 'slug'])

    op.create_table(
        'public_library_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE')),
        sa.Column('material_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('educational_materials.id', ondelete='SET NULL')),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('category', sa.String(length=100)),
        sa.Column('download_url', sa.String(length=500)),
        sa.Column('preview_image_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('file_uploads.id')),
        sa.Column('status', sa.Enum(name='publiccontentstatus'), nullable=False, server_default='draft'),
        sa.Column('published_at', sa.DateTime(timezone=True)),
        sa.Column('created_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('updated_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_public_library_items_school_category', 'public_library_items', ['school_id', 'category'], unique=False)

    op.create_table(
        'public_content_versions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('content_type', sa.Enum(name='publiccontenttype'), nullable=False),
        sa.Column('content_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('payload', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('change_type', sa.Enum(name='publiccontentchangetype'), nullable=False),
        sa.Column('status', sa.Enum(name='publiccontentstatus'), nullable=False),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE')),
        sa.Column('changed_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    op.create_index('ix_public_content_versions_type_id', 'public_content_versions', ['content_type', 'content_id'], unique=False)


def downgrade():
    op.drop_index('ix_public_content_versions_type_id', table_name='public_content_versions')
    op.drop_table('public_content_versions')

    op.drop_index('ix_public_library_items_school_category', table_name='public_library_items')
    op.drop_table('public_library_items')

    op.drop_constraint('uq_public_events_school_slug', 'public_events_content', type_='unique')
    op.drop_index('ix_public_events_content_school_start', table_name='public_events_content')
    op.drop_table('public_events_content')

    op.drop_constraint('uq_public_news_school_slug', 'public_news', type_='unique')
    op.drop_index('ix_public_news_school_status', table_name='public_news')
    op.drop_table('public_news')

    op.drop_index('ix_public_testimonials_school_status', table_name='public_testimonials')
    op.drop_table('public_testimonials')

    op.drop_index('ix_public_course_highlights_school_order', table_name='public_course_highlights')
    op.drop_table('public_course_highlights')

    op.drop_index('ix_public_banners_school_status', table_name='public_banners')
    op.drop_table('public_banners')

    op.execute('DROP TYPE publiccontentchangetype')
    op.execute('DROP TYPE publiccontenttype')
    op.execute('DROP TYPE publiccontentstatus')
