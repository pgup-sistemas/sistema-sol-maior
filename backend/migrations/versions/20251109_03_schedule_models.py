"""Add course, teacher, room, availability and lesson tables.

Revision ID: 20251109_03_schedule_models
Revises: 20251109_02_guardian_student
Create Date: 2025-11-09 16:20:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision = "20251109_03_schedule_models"
down_revision = "20251109_02_guardian_student"
branch_labels = None
depends_on = None

COURSE_LEVEL_ENUM = sa.Enum(
    "beginner",
    "intermediate",
    "advanced",
    name="course_level_enum",
)

LESSON_STATUS_ENUM = sa.Enum(
    "scheduled",
    "confirmed",
    "completed",
    "cancelled",
    "rescheduled",
    name="lesson_status_enum",
)

TEACHER_CONTRACT_TYPE_ENUM = sa.Enum(
    "clt",
    "pj",
    "freelance",
    name="teacher_contract_type_enum",
)


def upgrade() -> None:
    bind = op.get_bind()

    COURSE_LEVEL_ENUM.create(bind, checkfirst=True)
    LESSON_STATUS_ENUM.create(bind, checkfirst=True)
    TEACHER_CONTRACT_TYPE_ENUM.create(bind, checkfirst=True)

    op.create_table(
        "courses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column(
            "school_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("schools.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=100)),
        sa.Column("instrument", sa.String(length=100), nullable=False),
        sa.Column("level", COURSE_LEVEL_ENUM, nullable=False),
        sa.Column("duration_weeks", sa.Integer(), nullable=False, server_default="52"),
        sa.Column("lessons_per_week", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("lesson_duration", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("group_allowed", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("max_group_size", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("min_age", sa.Integer()),
        sa.Column("max_age", sa.Integer()),
        sa.Column("description", sa.Text()),
        sa.Column("requirements", sa.Text()),
        sa.Column("monthly_price", sa.Numeric(10, 2), nullable=False, server_default="0.00"),
        sa.Column("enrollment_fee", sa.Numeric(10, 2), nullable=False, server_default="0.00"),
        sa.Column("material_fee", sa.Numeric(10, 2), nullable=False, server_default="0.00"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint("duration_weeks > 0", name="ck_courses_duration_weeks_positive"),
        sa.CheckConstraint("lessons_per_week > 0", name="ck_courses_lessons_per_week_positive"),
        sa.CheckConstraint("lesson_duration IN (30,45,60)", name="ck_courses_lesson_duration_enum"),
        sa.CheckConstraint("max_group_size > 0", name="ck_courses_max_group_size_positive"),
    )
    op.create_index("ix_courses_school_id", "courses", ["school_id"], unique=False)
    op.create_index("ix_courses_school_id_active", "courses", ["school_id", "is_active"], unique=False)
    op.create_index("ix_courses_instrument", "courses", ["instrument"], unique=False)

    op.create_table(
        "teachers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column(
            "school_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("schools.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            unique=True,
        ),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("specialization", sa.String(length=255)),
        sa.Column("bio", sa.Text()),
        sa.Column("email", sa.String(length=255)),
        sa.Column("phone", sa.String(length=20)),
        sa.Column("cpf", sa.String(length=14), unique=True),
        sa.Column("rg", sa.String(length=20)),
        sa.Column("hire_date", sa.Date(), server_default=text("CURRENT_DATE")),
        sa.Column("contract_type", TEACHER_CONTRACT_TYPE_ENUM, nullable=False, server_default="freelance"),
        sa.Column("hourly_rate", sa.Numeric(10, 2), nullable=False, server_default="0.00"),
        sa.Column("commission_rate", sa.Numeric(5, 2), nullable=False, server_default="0.00"),
        sa.Column("bank_account", sa.String(length=50)),
        sa.Column("pix_key", sa.String(length=100)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("photo_url", sa.String(length=500)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_teachers_school_id", "teachers", ["school_id"], unique=False)
    op.create_index("ix_teachers_school_id_active", "teachers", ["school_id", "is_active"], unique=False)

    op.create_table(
        "rooms",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column(
            "school_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("schools.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("code", sa.String(length=20)),
        sa.Column("capacity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("floor", sa.Integer()),
        sa.Column("equipment", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=text("'[]'::jsonb")),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("school_id", "code", name="uq_rooms_school_code"),
        sa.CheckConstraint("capacity > 0", name="ck_rooms_capacity_positive"),
    )
    op.create_index("ix_rooms_school_id", "rooms", ["school_id"], unique=False)
    op.create_index("ix_rooms_school_id_available", "rooms", ["school_id", "is_available"], unique=False)

    op.create_table(
        "teacher_availabilities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column(
            "teacher_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("teachers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("day_of_week", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("default_duration", sa.Integer(), nullable=False, server_default="60"),
        sa.Column(
            "room_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("rooms.id", ondelete="SET NULL"),
        ),
        sa.Column("is_recurring", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("valid_from", sa.Date(), server_default=text("CURRENT_DATE")),
        sa.Column("valid_until", sa.Date()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint("end_time > start_time", name="ck_teacher_availabilities_time_window"),
        sa.CheckConstraint(
            "day_of_week >= 0 AND day_of_week <= 6",
            name="ck_teacher_availabilities_day_of_week_range",
        ),
        sa.CheckConstraint(
            "default_duration IN (30,45,60)",
            name="ck_teacher_availabilities_default_duration_enum",
        ),
    )
    op.create_index(
        "ix_teacher_availabilities_teacher_day",
        "teacher_availabilities",
        ["teacher_id", "day_of_week"],
        unique=False,
    )

    op.create_table(
        "lessons",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column(
            "school_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("schools.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "teacher_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("teachers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "room_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("rooms.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "course_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("courses.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("is_group", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("max_students", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("duration", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("status", LESSON_STATUS_ENUM, nullable=False, server_default="scheduled"),
        sa.Column("cancellation_reason", sa.Text()),
        sa.Column(
            "cancelled_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
        ),
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.Column("makeup_lesson", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "original_lesson_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("lessons.id", ondelete="SET NULL"),
        ),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint("end_time > start_time", name="ck_lessons_time_window"),
        sa.CheckConstraint("max_students > 0", name="ck_lessons_max_students_positive"),
        sa.CheckConstraint("duration IN (30,45,60)", name="ck_lessons_duration_enum"),
        sa.UniqueConstraint(
            "room_id",
            "date",
            "start_time",
            name="uq_lessons_active_slot",
            postgresql_where=sa.text("status NOT IN ('cancelled', 'rescheduled')"),
        ),
    )
    op.create_index("ix_lessons_school_id", "lessons", ["school_id"], unique=False)
    op.create_index("ix_lessons_school_id_date_status", "lessons", ["school_id", "date", "status"], unique=False)
    op.create_index("ix_lessons_teacher_id_date", "lessons", ["teacher_id", "date"], unique=False)
    op.create_index("ix_lessons_room_id_date", "lessons", ["room_id", "date"], unique=False)

    enable_rls(bind)


def enable_rls(bind) -> None:
    tables_with_school_scope = ["courses", "teachers", "rooms", "lessons"]

    for table in tables_with_school_scope:
        bind.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
        bind.execute(text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
        bind.execute(
            text(
                f"""
                CREATE POLICY {table}_tenant_isolation ON {table}
                USING (school_id::text = current_setting('solmaior.school_id', true))
                WITH CHECK (school_id::text = current_setting('solmaior.school_id', true));
                """
            )
        )

    bind.execute(text("ALTER TABLE teacher_availabilities ENABLE ROW LEVEL SECURITY"))
    bind.execute(text("ALTER TABLE teacher_availabilities FORCE ROW LEVEL SECURITY"))
    bind.execute(
        text(
            """
            CREATE POLICY teacher_availabilities_tenant_isolation ON teacher_availabilities
            USING (
                EXISTS (
                    SELECT 1 FROM teachers t
                    WHERE t.id = teacher_availabilities.teacher_id
                    AND t.school_id::text = current_setting('solmaior.school_id', true)
                )
            )
            WITH CHECK (
                EXISTS (
                    SELECT 1 FROM teachers t
                    WHERE t.id = teacher_availabilities.teacher_id
                    AND t.school_id::text = current_setting('solmaior.school_id', true)
                )
            );
            """
        )
    )


def downgrade() -> None:
    bind = op.get_bind()

    disable_policies(bind)

    op.drop_index("ix_lessons_room_id_date", table_name="lessons")
    op.drop_index("ix_lessons_teacher_id_date", table_name="lessons")
    op.drop_index("ix_lessons_school_id_date_status", table_name="lessons")
    op.drop_index("ix_lessons_school_id", table_name="lessons")
    op.drop_table("lessons")

    op.drop_index("ix_teacher_availabilities_teacher_day", table_name="teacher_availabilities")
    op.drop_table("teacher_availabilities")

    op.drop_index("ix_rooms_school_id_available", table_name="rooms")
    op.drop_index("ix_rooms_school_id", table_name="rooms")
    op.drop_table("rooms")

    op.drop_index("ix_teachers_school_id_active", table_name="teachers")
    op.drop_index("ix_teachers_school_id", table_name="teachers")
    op.drop_table("teachers")

    op.drop_index("ix_courses_instrument", table_name="courses")
    op.drop_index("ix_courses_school_id_active", table_name="courses")
    op.drop_index("ix_courses_school_id", table_name="courses")
    op.drop_table("courses")

    LESSON_STATUS_ENUM.drop(bind, checkfirst=True)
    TEACHER_CONTRACT_TYPE_ENUM.drop(bind, checkfirst=True)
    COURSE_LEVEL_ENUM.drop(bind, checkfirst=True)


def disable_policies(bind) -> None:
    for table in ["courses", "teachers", "rooms", "lessons"]:
        bind.execute(text(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}"))
        bind.execute(text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))

    bind.execute(text("DROP POLICY IF EXISTS teacher_availabilities_tenant_isolation ON teacher_availabilities"))
    bind.execute(text("ALTER TABLE teacher_availabilities DISABLE ROW LEVEL SECURITY"))
