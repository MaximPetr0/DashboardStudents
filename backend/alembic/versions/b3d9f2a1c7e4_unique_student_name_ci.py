"""unique student name (case-insensitive)

Revision ID: b3d9f2a1c7e4
Revises: 8747bf374eca
Create Date: 2026-11-24 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b3d9f2a1c7e4'
down_revision: Union[str, Sequence[str], None] = '8747bf374eca'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(
        'uq_students_name_lower',
        'students',
        [sa.text('lower(name)')],
        unique=True,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_students_name_lower', table_name='students')
