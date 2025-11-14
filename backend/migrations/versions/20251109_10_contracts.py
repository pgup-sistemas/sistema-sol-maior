"""Create contracts table with RLS.

Revision ID: 20251109_10_contracts
Revises: 20251109_09_academic_calendar
Create Date: 2025-11-09 19:46:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision = "20251109_10_contracts"
down_revision = "20251109_09_academic_calendar"
branch_labels = None
depends_on = None

CONTRACT_STATUS_ENUM = sa.Enum(
    "draft",
    "pending_signature",
    "signed",
    "active",
    "expired",
    "cancelled",
    name="contract_status_enum",
)


def upgrade() -> None:
    bind = op.get_bind()

    CONTRACT_STATUS_ENUM.create(bind, checkfirst=True)

    op.create_table(
        "contracts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "school_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("schools.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "course_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("courses.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "guardian_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("guardians.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("contract_number", sa.String(length=50), unique=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("monthly_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("enrollment_fee", sa.Numeric(10, 2), nullable=False, server_default="0.00"),
        sa.Column("material_fee", sa.Numeric(10, 2), nullable=False, server_default="0.00"),
        sa.Column("discount_percentage", sa.Numeric(5, 2), nullable=False, server_default="0.00"),
        sa.Column("discount_reason", sa.Text()),
        sa.Column("payment_day", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("pdf_document_url", sa.String(length=500)),
        sa.Column("signed_pdf_url", sa.String(length=500)),
        sa.Column("status", CONTRACT_STATUS_ENUM, nullable=False, server_default="draft"),
        sa.Column("signed_at", sa.DateTime(timezone=True)),
        sa.Column(
            "signed_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("ip_address", sa.String(length=45)),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("end_date > start_date", name="ck_contracts_date_range"),
        sa.CheckConstraint("monthly_amount >= 0", name="ck_contracts_monthly_amount_positive"),
        sa.CheckConstraint("payment_day >= 1 AND payment_day <= 28", name="ck_contracts_payment_day_range"),
    )

    op.create_index("ix_contracts_school_id_status", "contracts", ["school_id", "status"], unique=False)
    op.create_index("ix_contracts_student_id", "contracts", ["student_id"], unique=False)
    op.create_index("ix_contracts_contract_number", "contracts", ["contract_number"], unique=False)

    enable_rls(bind)


def downgrade() -> None:
    bind = op.get_bind()

    disable_rls(bind)

    op.drop_index("ix_contracts_contract_number", table_name="contracts")
    op.drop_index("ix_contracts_student_id", table_name="contracts")
    op.drop_index("ix_contracts_school_id_status", table_name="contracts")
    op.drop_table("contracts")

    CONTRACT_STATUS_ENUM.drop(bind, checkfirst=True)


def enable_rls(bind) -> None:
    bind.execute(text("ALTER TABLE contracts ENABLE ROW LEVEL SECURITY"))
    bind.execute(text("ALTER TABLE contracts FORCE ROW LEVEL SECURITY"))
    bind.execute(
        text(
            """
            CREATE POLICY contracts_tenant_isolation ON contracts
            USING (school_id::text = current_setting('solmaior.school_id', true))
            WITH CHECK (school_id::text = current_setting('solmaior.school_id', true));
            """
        )
    )


def disable_rls(bind) -> None:
    bind.execute(text("DROP POLICY IF EXISTS contracts_tenant_isolation ON contracts"))
    bind.execute(text("ALTER TABLE contracts DISABLE ROW LEVEL SECURITY"))
