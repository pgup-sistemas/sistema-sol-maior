"""Add performance indexes for critical queries

Revision ID: 20251111_04_performance_indexes
Revises: 20251111_03_recital_waitlist
Create Date: 2025-11-11 23:36:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251111_04_performance_indexes'
down_revision = '20251111_03_recital_waitlist'
branch_labels = None
depends_on = None

def upgrade():
    # Performance indexes for dashboard queries
    op.create_index('ix_payments_paid_at_month', 'payments', ['paid_at', 'school_id'], unique=False)
    op.create_index('ix_payments_due_date_status', 'payments', ['due_date', 'status', 'school_id'], unique=False)

    # Student portal performance indexes
    op.create_index('ix_lessons_date_status_school', 'lessons', ['date', 'status', 'school_id'], unique=False)
    op.create_index('ix_attendance_student_date', 'attendance', ['student_id', 'marked_at'], unique=False)

    # Notification system indexes
    op.create_index('ix_notifications_user_read_created', 'notifications', ['user_id', 'read', 'created_at'], unique=False)
    op.create_index('ix_notifications_school_created', 'notifications', ['school_id', 'created_at'], unique=False)

    # Search and filter optimization
    op.create_index('ix_students_name_school', 'students', ['name', 'school_id'], unique=False)
    op.create_index('ix_teachers_name_school', 'teachers', ['name', 'school_id'], unique=False)
    op.create_index('ix_courses_name_school', 'courses', ['name', 'school_id'], unique=False)

    # Material access optimization
    op.create_index('ix_educational_materials_category_paid', 'educational_materials', ['category', 'is_paid', 'school_id'], unique=False)
    op.create_index('ix_material_purchases_student_date', 'material_purchases', ['student_id', 'purchased_at'], unique=False)

    # Ticket system performance
    op.create_index('ix_communication_tickets_assigned_created', 'communication_tickets', ['assigned_to_id', 'created_at'], unique=False)
    op.create_index('ix_ticket_messages_ticket_created', 'ticket_messages', ['ticket_id', 'created_at'], unique=False)

    # Calendar performance
    op.create_index('ix_calendar_events_status_start', 'calendar_events', ['status', 'start_time', 'school_id'], unique=False)

    # Renewal system optimization
    op.create_index('ix_enrollment_renewals_status_expires', 'enrollment_renewals', ['status', 'expires_at'], unique=False)

    # Composite indexes for complex queries
    op.create_index('ix_payments_student_status_due', 'payments', ['student_id', 'status', 'due_date'], unique=False)
    op.create_index('ix_lessons_teacher_date_status', 'lessons', ['teacher_id', 'date', 'status'], unique=False)


def downgrade():
    # Drop all performance indexes
    op.drop_index('ix_payments_paid_at_month')
    op.drop_index('ix_payments_due_date_status')
    op.drop_index('ix_lessons_date_status_school')
    op.drop_index('ix_attendance_student_date')
    op.drop_index('ix_notifications_user_read_created')
    op.drop_index('ix_notifications_school_created')
    op.drop_index('ix_students_name_school')
    op.drop_index('ix_teachers_name_school')
    op.drop_index('ix_courses_name_school')
    op.drop_index('ix_educational_materials_category_paid')
    op.drop_index('ix_material_purchases_student_date')
    op.drop_index('ix_communication_tickets_assigned_created')
    op.drop_index('ix_ticket_messages_ticket_created')
    op.drop_index('ix_calendar_events_status_start')
    op.drop_index('ix_enrollment_renewals_status_expires')
    op.drop_index('ix_payments_student_status_due')
    op.drop_index('ix_lessons_teacher_date_status')