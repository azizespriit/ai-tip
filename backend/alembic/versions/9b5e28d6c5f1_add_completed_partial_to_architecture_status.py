"""add completed_partial to architecture_status enum

Revision ID: 9b5e28d6c5f1
Revises: a97afe8bf48a
Create Date: 2026-03-28 11:20:00.000000
"""

from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "9b5e28d6c5f1"
down_revision: Union[str, None] = "a97afe8bf48a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE architecture_status ADD VALUE IF NOT EXISTS 'completed_partial'")


def downgrade() -> None:
    # PostgreSQL does not support removing enum values safely in-place.
    pass
