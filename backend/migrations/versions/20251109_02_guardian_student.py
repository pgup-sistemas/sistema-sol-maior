"""Add guardian, student, student_guardian tables and enums.

Revision ID: 20251109_02_guardian_student
Revises: 20251109_01_initial_core
Create Date: 2025-11-09 15:18:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import text

revision = "20251109_02_guardian_student"
down_revision = "20251109_01_initial_core"
branch_labels = None
depends_on = None

GUARDIAN_RELATIONSHIP_ENUM = sa.Enum(
    "mother",
    "father",
    "guardian",
    "other",
    name="guardian_relationship_enum",
)

STUDENT_STATUS_ENUM = sa.Enum(
    "active",
    "inactive",
    "graduated",
    "suspended",
    name="student_status_enum",
)


def upgrade() -> None:
    bind = op.get_bind()

    GUARDIAN_RELATIONSHIP_ENUM.create(bind, checkfirst=True)
    STUDENT_STATUS_ENUM.create(bind, checkfirst=True)

    op.create_table(
        "guardians",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column("school_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), unique=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("relationship", GUARDIAN_RELATIONSHIP_ENUM, nullable=False),
        sa.Column("cpf", sa.String(length=14), unique=True),
        sa.Column("rg", sa.String(length=20)),
        sa.Column("phone", sa.String(length=20)),
        sa.Column("phone_secondary", sa.String(length=20)),
        sa.Column("email", sa.String(length=255)),
        sa.Column("address", sa.Text()),
        sa.Column("city", sa.String(length=100)),
        sa.Column("state", sa.String(length=2)),
        sa.Column("zip_code", sa.String(length=10)),
        sa.Column("authorized_pickup", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("emergency_contact", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", name="uq_guardians_user_id"),
        sa.UniqueConstraint("cpf", name="uq_guardians_cpf"),
    )
    op.create_index("ix_guardians_school_id", "guardians", ["school_id"], unique=False)

    op.create_table(
        "students",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column("school_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), unique=True),
        sa.Column("registration_number", sa.String(length=50), unique=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=False),
        sa.Column("email", sa.String(length=255), unique=True),
        sa.Column("phone", sa.String(length=20)),
        sa.Column("cpf", sa.String(length=14), unique=True),
        sa.Column("rg", sa.String(length=20)),
        sa.Column("address", sa.Text()),
        sa.Column("city", sa.String(length=100)),
        sa.Column("state", sa.String(length=2)),
        sa.Column("zip_code", sa.String(length=10)),
        sa.Column("status", STUDENT_STATUS_ENUM, nullable=False, server_default="active"),
        sa.Column("enrollment_date", sa.Date(), server_default=text("CURRENT_DATE")),
        sa.Column("graduation_date", sa.Date()),
        sa.Column("photo_url", sa.String(length=500)),
        sa.Column("medical_info", sa.Text()),
        sa.Column("allergies", sa.Text()),
        sa.Column("emergency_contact_name", sa.String(length=200)),
        sa.Column("emergency_contact_phone", sa.String(length=20)),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("registration_number", name="uq_students_registration_number"),
        sa.UniqueConstraint("email", name="uq_students_email"),
        sa.UniqueConstraint("cpf", name="uq_students_cpf"),
        sa.UniqueConstraint("user_id", name="uq_students_user_id"),
    )
    op.create_index("ix_students_school_id", "students", ["school_id"], unique=False)
    op.create_index("ix_students_school_id_status", "students", ["school_id", "status"], unique=False)

    op.create_table(
        "student_guardians",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column("student_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("guardian_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("guardians.id", ondelete="CASCADE"), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_financial_responsible", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("can_authorize_medical", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("student_id", "guardian_id", name="uq_student_guardian_pair"),
    )
    op.create_index("ix_student_guardians_student_id", "student_guardians", ["student_id"], unique=False)
    op.create_index("ix_student_guardians_guardian_id", "student_guardians", ["guardian_id"], unique=False)

    enable_rls(bind)


def enable_rls(bind) -> None:
    for table in ["guardians", "students", "student_guardians"]:
        bind.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
        bind.execute(text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))

    bind.execute(text(
        """
        CREATE POLICY guardians_tenant_isolation ON guardians
        USING (school_id::text = current_setting('solmaior.school_id', true))
        WITH CHECK (school_id::text = current_setting('solmaior.school_id', true));
        """
    ))

    bind.execute(text(
        """
        CREATE POLICY students_tenant_isolation ON students
        USING (school_id::text = current_setting('solmaior.school_id', true))
        WITH CHECK (school_id::text = current_setting('solmaior.school_id', true));
        """
    ))

    bind.execute(text(
        """
        CREATE POLICY student_guardians_tenant_isolation ON student_guardians
        USING (
            EXISTS (
                SELECT 1 FROM students s
                WHERE s.id = student_guardians.student_id
                AND s.school_id::text = current_setting('solmaior.school_id', true)
            )
        )
        WITH CHECK (
            EXISTS (
                SELECT 1 FROM students s
                WHERE s.id = student_guardians.student_id
                AND s.school_id::text = current_setting('solmaior.school_id', true)
            )
        );
        """
    ))


def downgrade() -> None:
    bind = op.get_bind()

    for policy, table in [
        ("student_guardians_tenant_isolation", "student_guardians"),
        ("students_tenant_isolation", "students"),
        ("guardians_tenant_isolation", "guardians"),
    ]:
        bind.execute(text(f"DROP POLICY IF EXISTS {policy} ON {table}"))
        bind.execute(text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))

    op.drop_index("ix_student_guardians_guardian_id", table_name="student_guardians")
    op.drop_index("ix_student_guardians_student_id", table_name="student_guardians")
    op.drop_table("student_guardians")

    op.drop_index("ix_students_school_id_status", table_name="students")
    op.drop_index("ix_students_school_id", table_name="students")
    op.drop_table("students")

    op.drop_index("ix_guardians_school_id", table_name="guardians")
    op.drop_table("guardians")

    STUDENT_STATUS_ENUM.drop(bind, checkfirst=True)
    GUARDIAN_RELATIONSHIP_ENUM.drop(bind, checkfirst=True)
