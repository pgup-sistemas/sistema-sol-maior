"""Create payments table with RLS.

Revision ID: 20251109_11_payments
Revises: 20251109_10_contracts
Create Date: 2025-11-09 20:06:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision = "20251109_11_payments"
down_revision = "20251109_10_contracts"
branch_labels = None
depends_on = None

PAYMENT_STATUS_ENUM = sa.Enum(
    "pending",
    "processing",
    "completed",
    "failed",
    "refunded",
    name="payment_status_enum",
)


def upgrade() -> None:
    bind = op.get_bind()

    PAYMENT_STATUS_ENUM.create(bind, checkfirst=True)

    op.create_table(
        "payments",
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
            "contract_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("contracts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "course_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("courses.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "guardian_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("guardians.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("payment_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True)),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("discount_amount", sa.Numeric(10, 2), nullable=False, server_default="0.00"),
        sa.Column("net_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("status", PAYMENT_STATUS_ENUM, nullable=False, server_default="pending"),
        sa.Column("payment_method", sa.String(length=50)),
        sa.Column("transaction_id", sa.String(length=100), unique=True),
        sa.Column("gateway_response", postgresql.JSONB),
        sa.Column("notes", sa.Text()),
        sa.Column(
            "processed_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("amount >= 0", name="ck_payments_amount_positive"),
        sa.CheckConstraint("discount_amount >= 0", name="ck_payments_discount_positive"),
        sa.CheckConstraint("net_amount >= 0", name="ck_payments_net_positive"),
    )

    op.create_index("ix_payments_school_id_status", "payments", ["school_id", "status"], unique=False)
    op.create_index("ix_payments_student_id", "payments", ["student_id"], unique=False)
    op.create_index("ix_payments_due_date", "payments", ["due_date"], unique=False)

    enable_rls(bind)


def downgrade() -> None:
    bind = op.get_bind()

    disable_rls(bind)

    op.drop_index("ix_payments_due_date", table_name="payments")
    op.drop_index("ix_payments_student_id", table_name="payments")
    op.drop_index("ix_payments_school_id_status", table_name="payments")
    op.drop_table("payments")

    PAYMENT_STATUS_ENUM.drop(bind, checkfirst=True)


def enable_rls(bind) -> None:
    bind.execute(text("ALTER TABLE payments ENABLE ROW LEVEL SECURITY"))
    bind.execute(text("ALTER TABLE payments FORCE ROW LEVEL SECURITY"))
    bind.execute(
        text(
            """
            CREATE POLICY payments_tenant_isolation ON payments
            USING (school_id::text = current_setting('solmaior.school_id', true))
            WITH CHECK (school_id::text = current_setting('solmaior.school_id', true));
            """
        )
    )


def disable_rls(bind) -> None:
    bind.execute(text("DROP POLICY IF EXISTS payments_tenant_isolation ON payments"))
    bind.execute(text("ALTER TABLE payments DISABLE ROW LEVEL SECURITY"))
