"""Fix color_hex column type in calendar_events

Revision ID: 20251113_01_fix_color_hex_column
Revises: 20251111_04_performance_indexes
Create Date: 2025-11-13 02:54:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251113_01_fix_color_hex_column'
down_revision = '20251111_04_performance_indexes'
branch_labels = None
depends_on = None


def upgrade():
    # Alter color_hex column from binary to VARCHAR(7) in calendar_events
    op.alter_column('calendar_events', 'color_hex',
                    existing_type=sa.LargeBinary(),
                    type_=sa.String(length=7),
                    existing_nullable=True,
                    postgresql_using='encode(color_hex, \'escape\')::VARCHAR(7)')


def downgrade():
    # Revert color_hex column back to binary
    op.alter_column('calendar_events', 'color_hex',
                    existing_type=sa.String(length=7),
                    type_=sa.LargeBinary(),
                    existing_nullable=True,
                    postgresql_using='decode(color_hex, \'escape\')')