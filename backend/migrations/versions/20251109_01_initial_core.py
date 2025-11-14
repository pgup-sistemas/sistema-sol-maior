"""Initial core schema with RLS and RBAC seeds.

Revision ID: 20251109_01_initial_core
Revises: 
Create Date: 2025-11-09 15:10:00.000000
"""

from __future__ import annotations

from datetime import datetime

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision = "20251109_01_initial_core"
down_revision = None
branch_labels = None
depends_on = None

ROLE_PERMISSIONS = {
    "admin": {
        "description": "Proprietário da escola - acesso total",
        "scope": "school_level",
        "permissions": ["*"],
    },
    "secretary": {
        "description": "Secretaria - gestão operacional",
        "scope": "school_level",
        "permissions": [
            "students.read",
            "students.create",
            "students.update",
            "guardians.manage",
            "lessons.read",
            "lessons.create",
            "lessons.update",
            "lessons.cancel",
            "attendance.manage",
            "tickets.read",
            "tickets.handle",
            "reschedules.approve",
            "waitlist.manage",
            "waitlist.convert",
            "contracts.create",
            "contracts.view",
            "renewals.send",
            "renewals.process",
            "payments.view",
            "receipts.generate",
            "rooms.manage",
            "calendar.manage",
        ],
    },
    "teacher": {
        "description": "Professor - gestão pedagógica",
        "scope": "teacher_level",
        "permissions": [
            "students.read_assigned",
            "lessons.read_own",
            "lessons.update_own",
            "attendance.mark_own",
            "feedback.create",
            "feedback.read",
            "homework.create",
            "homework.grade",
            "materials.upload",
            "materials.read",
            "availability.manage_own",
            "tickets.create",
            "reschedules.request",
        ],
    },
    "student": {
        "description": "Aluno - acesso limitado",
        "scope": "student_level",
        "permissions": [
            "profile.read_own",
            "profile.update_own",
            "lessons.read_own",
            "attendance.read_own",
            "feedback.read_own",
            "homework.view_own",
            "homework.submit",
            "materials.read_enrolled",
            "materials.purchase",
            "tickets.create_own",
            "renewals.confirm_own",
            "recitals.register",
        ],
    },
    "guardian": {
        "description": "Responsável - acesso aos dados do aluno",
        "scope": "guardian_level",
        "permissions": [
            "student.read_child",
            "lessons.read_child",
            "attendance.read_child",
            "feedback.read_child",
            "homework.read_child",
            "payments.view_child",
            "payments.pay",
            "contracts.sign",
            "renewals.confirm",
            "tickets.create_for_child",
        ],
    },
}


USER_ROLE_ENUM = sa.Enum(
    "admin",
    "secretary",
    "teacher",
    "student",
    "guardian",
    name="user_role_enum",
)

ROLE_SCOPE_ENUM = sa.Enum(
    "school_level",
    "teacher_level",
    "student_level",
    "guardian_level",
    name="role_scope_enum",
)


def upgrade() -> None:
    bind = op.get_bind()

    # Create required enums first
    USER_ROLE_ENUM.create(bind, checkfirst=True)
    ROLE_SCOPE_ENUM.create(bind, checkfirst=True)

    op.create_table(
        "schools",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("tenant_code", sa.String(length=50), nullable=False),
        sa.Column("slug", sa.String(length=100)),
        sa.Column("address", sa.Text()),
        sa.Column("city", sa.String(length=100)),
        sa.Column("state", sa.String(length=2)),
        sa.Column("zip_code", sa.String(length=10)),
        sa.Column("country", sa.String(length=3), nullable=False, server_default="BRA"),
        sa.Column("contact_email", sa.String(length=255), nullable=False),
        sa.Column("contact_phone", sa.String(length=20)),
        sa.Column("timezone", sa.String(length=50), nullable=False, server_default="America/Sao_Paulo"),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="BRL"),
        sa.Column("locale", sa.String(length=10), nullable=False, server_default="pt_BR"),
        sa.Column("logo_url", sa.String(length=500)),
        sa.Column("website", sa.String(length=255)),
        sa.Column("plan", sa.String(length=20), nullable=False, server_default="freemium"),
        sa.Column("max_students", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("trial_ends_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("tenant_code", name="uq_schools_tenant_code"),
        sa.CheckConstraint("max_students > 0", name="ck_schools_max_students_positive"),
    )
    op.create_index("ix_schools_name", "schools", ["name"], unique=False)
    op.create_index("ix_schools_tenant_code", "schools", ["tenant_code"], unique=False)
    op.create_index("ix_schools_tenant_code_active", "schools", ["tenant_code", "is_active"], unique=False)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column("school_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", USER_ROLE_ENUM, nullable=False),
        sa.Column("phone", sa.String(length=20)),
        sa.Column("cpf", sa.String(length=14)),
        sa.Column("date_of_birth", sa.Date()),
        sa.Column("avatar_url", sa.String(length=500)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("email_verified_at", sa.DateTime(timezone=True)),
        sa.Column("mfa_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("mfa_secret", sa.String(length=255)),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
        sa.Column("last_login_ip", sa.String(length=45)),
        sa.Column("failed_login_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True)),
        sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("preferences", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.CheckConstraint("failed_login_attempts >= 0", name="ck_users_failed_attempts_positive"),
        sa.UniqueConstraint("cpf", name="uq_users_cpf"),
    )
    op.create_index("ix_users_school_id", "users", ["school_id"], unique=False)
    op.create_index("ix_users_email", "users", ["email"], unique=False)
    op.create_index("ix_users_school_id_email", "users", ["school_id", "email"], unique=False)
    op.create_index("ix_users_school_id_role", "users", ["school_id", "role"], unique=False)

    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(length=255), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_revoked", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("device_info", sa.String(length=500)),
        sa.Column("ip_address", sa.String(length=45)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("token_hash", name="uq_refresh_tokens_hash"),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"], unique=False)
    op.create_index("ix_refresh_tokens_user_revoked", "refresh_tokens", ["user_id", "is_revoked"], unique=False)

    op.create_table(
        "password_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_password_history_user_created", "password_history", ["user_id", "created_at"], unique=False)

    op.create_table(
        "roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("scope", ROLE_SCOPE_ENUM, nullable=False),
        sa.Column("permissions", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("name", name="uq_roles_name"),
    )

    seed_roles()
    enable_rls(bind)


def seed_roles() -> None:
    now = datetime.utcnow()
    records = []
    for key, data in ROLE_PERMISSIONS.items():
        records.append(
            {
                "name": key,
                "description": data["description"],
                "scope": data["scope"],
                "permissions": data["permissions"],
                "created_at": now,
                "updated_at": now,
            }
        )
    op.bulk_insert(sa.table(
        "roles",
        sa.column("name", sa.String),
        sa.column("description", sa.String),
        sa.column("scope", ROLE_SCOPE_ENUM),
        sa.column("permissions", postgresql.JSONB),
        sa.column("created_at", sa.DateTime),
        sa.column("updated_at", sa.DateTime),
    ), records)


def enable_rls(bind) -> None:
    tables_with_school_scope = ["users"]

    for table in ["schools", "users", "refresh_tokens", "password_history"]:
        bind.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))

    # For schools, enforce access by tenant_code via custom policy example; limited to admin use cases
    bind.execute(text(
        """
        CREATE POLICY schools_tenant_isolation ON schools
        USING (tenant_code = current_setting('solmaior.tenant_code', true))
        WITH CHECK (tenant_code = current_setting('solmaior.tenant_code', true));
        """
    ))

    for table in tables_with_school_scope:
        bind.execute(text(
            f"""
            CREATE POLICY {table}_tenant_isolation ON {table}
            USING (school_id::text = current_setting('solmaior.school_id', true))
            WITH CHECK (school_id::text = current_setting('solmaior.school_id', true));
            """
        ))

    # Ensure default deny if tenant context not set
    bind.execute(text("ALTER TABLE schools FORCE ROW LEVEL SECURITY"))
    bind.execute(text("ALTER TABLE users FORCE ROW LEVEL SECURITY"))
    bind.execute(text("ALTER TABLE refresh_tokens FORCE ROW LEVEL SECURITY"))
    bind.execute(text("ALTER TABLE password_history FORCE ROW LEVEL SECURITY"))


def downgrade() -> None:
    bind = op.get_bind()

    disable_policies(bind)

    op.drop_table("roles")
    op.drop_table("password_history")
    op.drop_index("ix_refresh_tokens_user_revoked", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_index("ix_users_school_id_role", table_name="users")
    op.drop_index("ix_users_school_id_email", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_school_id", table_name="users")
    op.drop_table("users")
    op.drop_index("ix_schools_tenant_code_active", table_name="schools")
    op.drop_index("ix_schools_tenant_code", table_name="schools")
    op.drop_index("ix_schools_name", table_name="schools")
    op.drop_table("schools")

    ROLE_SCOPE_ENUM.drop(bind, checkfirst=True)
    USER_ROLE_ENUM.drop(bind, checkfirst=True)


def disable_policies(bind) -> None:
    for table, policy in [
        ("password_history", "password_history_tenant_isolation"),
        ("refresh_tokens", "refresh_tokens_tenant_isolation"),
        ("users", "users_tenant_isolation"),
        ("schools", "schools_tenant_isolation"),
    ]:
        bind.execute(text(f"DROP POLICY IF EXISTS {policy} ON {table}"))
    for table in ["schools", "users", "refresh_tokens", "password_history"]:
        bind.execute(text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))
