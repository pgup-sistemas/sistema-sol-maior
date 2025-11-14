"""Add Phase 1-3 models: Financial, Recitals, Materials

Revision ID: 20251110_13_phase1_3_models
Revises: 20251109_12_extended_models
Create Date: 2025-11-10 15:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

# revision identifiers, used by Alembic.
revision: str = '20251110_13_phase1_3_models'
down_revision: Union[str, None] = '20251109_12_extended_models'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enums for new models
    op.execute("CREATE TYPE billing_cycle AS ENUM ('monthly', 'quarterly', 'semiannual', 'annual')")
    op.execute("CREATE TYPE subscription_status AS ENUM ('active', 'suspended', 'cancelled', 'pending')")
    op.execute("CREATE TYPE subscription_billing_cycle AS ENUM ('monthly', 'quarterly', 'semiannual', 'annual')")
    op.execute("CREATE TYPE invoice_status AS ENUM ('draft', 'sent', 'paid', 'overdue', 'cancelled')")
    op.execute("CREATE TYPE waitlist_status AS ENUM ('waiting', 'available', 'notified', 'converted', 'expired', 'cancelled')")
    op.execute("CREATE TYPE renewal_status AS ENUM ('pending', 'confirmed', 'declined', 'expired')")

    # ===== FASE 1: PAYMENT PLANS =====
    op.create_table(
        'payment_plans',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('billing_cycle', sa.Enum('monthly', 'quarterly', 'semiannual', 'annual', name='billing_cycle'), nullable=False, server_default='monthly'),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('setup_fee', sa.Numeric(10, 2), server_default='0.00'),
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.CheckConstraint('amount >= 0', name='ck_payment_plans_amount_positive'),
    )
    op.create_index('ix_payment_plans_school_id_active', 'payment_plans', ['school_id', 'is_active'])

    # ===== FASE 1: SUBSCRIPTIONS =====
    op.create_table(
        'subscriptions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('student_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('contract_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('contracts.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('plan_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('payment_plans.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('status', sa.Enum('active', 'suspended', 'cancelled', 'pending', name='subscription_status'), nullable=False, server_default='pending'),
        sa.Column('billing_cycle', sa.Enum('monthly', 'quarterly', 'semiannual', 'annual', name='subscription_billing_cycle'), nullable=False, server_default='monthly'),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('next_billing_date', sa.Date(), nullable=False, index=True),
        sa.Column('last_billing_date', sa.Date()),
        sa.Column('cancelled_at', sa.DateTime(timezone=True)),
        sa.Column('cancellation_reason', sa.Text()),
        sa.Column('trial_end_date', sa.Date()),
        sa.Column('auto_renew', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_subscriptions_school_id_status', 'subscriptions', ['school_id', 'status'])
    op.create_index('ix_subscriptions_student_id', 'subscriptions', ['student_id'])
    op.create_index('ix_subscriptions_next_billing_date', 'subscriptions', ['next_billing_date'])

    # ===== FASE 1: INVOICES =====
    op.create_table(
        'invoices',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('student_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('invoice_number', sa.String(50), nullable=False, unique=True, index=True),
        sa.Column('issue_date', sa.Date(), nullable=False),
        sa.Column('due_date', sa.Date(), nullable=False),
        sa.Column('subtotal', sa.Numeric(10, 2), nullable=False),
        sa.Column('discount', sa.Numeric(10, 2), server_default='0.00'),
        sa.Column('taxes', sa.Numeric(10, 2), server_default='0.00'),
        sa.Column('total', sa.Numeric(10, 2), nullable=False),
        sa.Column('status', sa.Enum('draft', 'sent', 'paid', 'overdue', 'cancelled', name='invoice_status'), nullable=False, server_default='draft'),
        sa.Column('pdf_url', sa.String(500)),
        sa.Column('payment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('payments.id', ondelete='SET NULL')),
        sa.Column('notes', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('invoice_number', name='uq_invoices_invoice_number'),
    )
    op.create_index('ix_invoices_school_id_status', 'invoices', ['school_id', 'status'])
    op.create_index('ix_invoices_invoice_number', 'invoices', ['invoice_number'])

    # ===== FASE 1: INVOICE ITEMS =====
    op.create_table(
        'invoice_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('invoice_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('invoices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('description', sa.String(255), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('unit_price', sa.Numeric(10, 2), nullable=False),
        sa.Column('total', sa.Numeric(10, 2), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.CheckConstraint('quantity > 0', name='ck_invoice_items_quantity_positive'),
    )
    op.create_index('ix_invoice_items_invoice_id', 'invoice_items', ['invoice_id'])

    # ===== FASE 1: WAITLIST ENTRIES =====
    op.create_table(
        'waitlist_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('student_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('preferred_teacher_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('teachers.id', ondelete='SET NULL')),
        sa.Column('preferred_day', sa.Integer()),
        sa.Column('preferred_time', sa.Time()),
        sa.Column('preferred_duration', sa.Integer()),
        sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('status', sa.Enum('waiting', 'available', 'notified', 'converted', 'expired', 'cancelled', name='waitlist_status'), nullable=False, server_default='waiting'),
        sa.Column('priority', sa.Integer(), server_default='0'),
        sa.Column('available_slot_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('lessons.id', ondelete='SET NULL')),
        sa.Column('notified_at', sa.DateTime(timezone=True)),
        sa.Column('converted_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL')),
        sa.Column('converted_at', sa.DateTime(timezone=True)),
        sa.Column('expires_at', sa.DateTime(timezone=True)),
        sa.Column('notes', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.CheckConstraint('preferred_day >= 0 AND preferred_day <= 6', name='ck_waitlist_preferred_day_range'),
    )
    op.create_index('ix_waitlist_entries_school_id_status', 'waitlist_entries', ['school_id', 'status'])
    op.create_index('ix_waitlist_entries_student_id', 'waitlist_entries', ['student_id'])
    op.create_index('ix_waitlist_entries_course_id', 'waitlist_entries', ['course_id'])
    op.create_index('ix_waitlist_entries_status_priority', 'waitlist_entries', ['status', 'priority'])

    # ===== FASE 1: ENROLLMENT RENEWALS =====
    op.create_table(
        'enrollment_renewals',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('student_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('previous_contract_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('contracts.id', ondelete='SET NULL')),
        sa.Column('new_contract_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('contracts.id', ondelete='SET NULL')),
        sa.Column('renewal_year', sa.Integer(), nullable=False),
        sa.Column('renewal_period', sa.String(20)),
        sa.Column('status', sa.Enum('pending', 'confirmed', 'declined', 'expired', name='renewal_status'), nullable=False, server_default='pending'),
        sa.Column('sent_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('reminder_sent_at', sa.DateTime(timezone=True)),
        sa.Column('confirmed_at', sa.DateTime(timezone=True)),
        sa.Column('declined_at', sa.DateTime(timezone=True)),
        sa.Column('confirmed_by_guardian_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('guardians.id', ondelete='SET NULL')),
        sa.Column('decline_reason', sa.Text()),
        sa.Column('reserved_lesson_slot_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('lessons.id', ondelete='SET NULL')),
        sa.Column('new_monthly_amount', sa.Numeric(10, 2)),
        sa.Column('discount_offered', sa.Numeric(5, 2), server_default='0.00'),
        sa.Column('early_bird_discount', sa.Boolean(), server_default='false'),
        sa.Column('notes', sa.Text()),
        sa.Column('expires_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_enrollment_renewals_school_year_status', 'enrollment_renewals', ['school_id', 'renewal_year', 'status'])
    op.create_index('ix_enrollment_renewals_student_id', 'enrollment_renewals', ['student_id'])

    # ===== FASE 2: RECITALS =====
    op.create_table(
        'recitals',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('date', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('location', sa.String(255), nullable=False),
        sa.Column('address', sa.Text()),
        sa.Column('type', sa.String(20), server_default='mixed'),
        sa.Column('capacity', sa.Integer()),
        sa.Column('base_fee', sa.Numeric(10, 2), server_default='0.00'),
        sa.Column('registration_deadline', sa.DateTime(timezone=True)),
        sa.Column('status', sa.String(30), server_default='draft'),
        sa.Column('poster_url', sa.String(500)),
        sa.Column('program_pdf_url', sa.String(500)),
        sa.Column('created_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_recitals_school_id_status', 'recitals', ['school_id', 'status'])
    op.create_index('ix_recitals_date', 'recitals', ['date'])

    # ===== FASE 2: RECITAL PARTICIPANTS =====
    op.create_table(
        'recital_participants',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('recital_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('recitals.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('student_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('guardian_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('guardians.id', ondelete='SET NULL')),
        sa.Column('confirmation_status', sa.String(20), server_default='invited'),
        sa.Column('confirmed_at', sa.DateTime(timezone=True)),
        sa.Column('performance_type', sa.String(20), server_default='solo'),
        sa.Column('performance_order', sa.Integer()),
        sa.Column('piece_title', sa.String(255)),
        sa.Column('piece_composer', sa.String(255)),
        sa.Column('additional_fee', sa.Numeric(10, 2), server_default='0.00'),
        sa.Column('payment_status', sa.String(20), server_default='pending'),
        sa.Column('payment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('payments.id', ondelete='SET NULL')),
        sa.Column('notes', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('recital_id', 'student_id', name='uq_recital_participants_recital_student'),
    )
    op.create_index('ix_recital_participants_recital_id_student_id', 'recital_participants', ['recital_id', 'student_id'])

    # ===== FASE 2: LESSON RESCHEDULES =====
    op.create_table(
        'lesson_reschedules',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('ticket_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tickets.id', ondelete='SET NULL')),
        sa.Column('original_lesson_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('lessons.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('new_lesson_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('lessons.id', ondelete='SET NULL')),
        sa.Column('initiated_by', sa.String(20), nullable=False),
        sa.Column('requested_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('justification', sa.Text(), nullable=False),
        sa.Column('approval_status', sa.String(20), server_default='pending'),
        sa.Column('approved_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL')),
        sa.Column('approved_at', sa.DateTime(timezone=True)),
        sa.Column('new_date', sa.Date()),
        sa.Column('new_start_time', sa.Time()),
        sa.Column('new_end_time', sa.Time()),
        sa.Column('new_room_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('rooms.id', ondelete='SET NULL')),
        sa.Column('reason_for_decline', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_lesson_reschedules_school_id_status', 'lesson_reschedules', ['school_id', 'approval_status'])
    op.create_index('ix_lesson_reschedules_original_lesson_id', 'lesson_reschedules', ['original_lesson_id'])

    # ===== FASE 3: CERTIFICATES =====
    op.create_table(
        'certificates',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('student_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('issue_date', sa.Date(), nullable=False),
        sa.Column('code', sa.String(50), nullable=False, unique=True, index=True),
        sa.Column('validation_url', sa.String(500)),
        sa.Column('pdf_file_url', sa.String(500), nullable=False),
        sa.Column('hours_completed', sa.Integer(), server_default='0'),
        sa.Column('grade', sa.Numeric(4, 2)),
        sa.Column('issued_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('template_used', sa.String(100)),
        sa.Column('notes', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('code', name='uq_certificates_code'),
    )
    op.create_index('ix_certificates_code', 'certificates', ['code'])
    op.create_index('ix_certificates_student_id', 'certificates', ['student_id'])

    # ===== FASE 3: EDUCATIONAL MATERIALS =====
    op.create_table(
        'educational_materials',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('category', sa.String(20), server_default='sheet_music'),
        sa.Column('file_url', sa.String(500), nullable=False),
        sa.Column('file_size_bytes', sa.BigInteger()),
        sa.Column('file_type', sa.String(50)),
        sa.Column('thumbnail_url', sa.String(500)),
        sa.Column('price', sa.Numeric(10, 2), server_default='0.00'),
        sa.Column('is_paid', sa.Boolean(), server_default='false'),
        sa.Column('visible_to_public', sa.Boolean(), server_default='false'),
        sa.Column('visible_to_students', sa.Boolean(), server_default='true'),
        sa.Column('download_count', sa.Integer(), server_default='0'),
        sa.Column('uploaded_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id', ondelete='SET NULL'), index=True),
        sa.Column('tags', postgresql.JSONB(astext_type=sa.Text()), server_default='[]'),
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_educational_materials_school_id_active', 'educational_materials', ['school_id', 'is_active'])
    op.create_index('ix_educational_materials_course_id', 'educational_materials', ['course_id'])
    op.create_index('ix_educational_materials_is_paid', 'educational_materials', ['is_paid'])

    # ===== FASE 3: MATERIAL PURCHASES =====
    op.create_table(
        'material_purchases',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('material_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('educational_materials.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('student_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('payment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('payments.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('purchased_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('material_id', 'student_id', name='uq_material_purchases_material_student'),
    )
    op.create_index('ix_material_purchases_material_id', 'material_purchases', ['material_id'])
    op.create_index('ix_material_purchases_student_id', 'material_purchases', ['student_id'])

    # ===== FASE 3: PUBLIC RESOURCES =====
    op.create_table(
        'public_resources',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('resource_type', sa.String(20), nullable=False),
        sa.Column('file_url', sa.String(500)),
        sa.Column('external_url', sa.String(500)),
        sa.Column('thumbnail_url', sa.String(500)),
        sa.Column('views_count', sa.Integer(), server_default='0'),
        sa.Column('uploaded_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('published', sa.Boolean(), server_default='true'),
        sa.Column('published_at', sa.DateTime(timezone=True)),
        sa.Column('tags', postgresql.JSONB(astext_type=sa.Text()), server_default='[]'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_public_resources_school_id_published', 'public_resources', ['school_id', 'published'])


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('public_resources')
    op.drop_table('material_purchases')
    op.drop_table('educational_materials')
    op.drop_table('certificates')
    op.drop_table('lesson_reschedules')
    op.drop_table('recital_participants')
    op.drop_table('recitals')
    op.drop_table('enrollment_renewals')
    op.drop_table('waitlist_entries')
    op.drop_table('invoice_items')
    op.drop_table('invoices')
    op.drop_table('subscriptions')
    op.drop_table('payment_plans')

    # Drop enums
    op.execute("DROP TYPE IF EXISTS renewal_status")
    op.execute("DROP TYPE IF EXISTS waitlist_status")
    op.execute("DROP TYPE IF EXISTS invoice_status")
    op.execute("DROP TYPE IF EXISTS subscription_billing_cycle")
    op.execute("DROP TYPE IF EXISTS subscription_status")
    op.execute("DROP TYPE IF EXISTS billing_cycle")
