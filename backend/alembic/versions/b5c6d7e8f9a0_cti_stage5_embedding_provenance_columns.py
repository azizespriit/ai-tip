"""cti stage5 embedding provenance columns

Revision ID: b5c6d7e8f9a0
Revises: a1b2c3d4e5f7
Create Date: 2026-04-05 14:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b5c6d7e8f9a0"
down_revision: Union[str, None] = "a1b2c3d4e5f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "cti_articles",
        sa.Column("embedding_model", sa.String(128), nullable=True),
    )
    op.add_column(
        "cti_articles",
        sa.Column("embedding_text_hash", sa.String(64), nullable=True),
    )
    op.add_column(
        "cti_articles",
        sa.Column("embedding_text_version", sa.String(16), nullable=True),
    )
    op.add_column(
        "cti_articles",
        sa.Column("vector_dimension", sa.Integer(), nullable=True),
    )
    op.add_column(
        "cti_articles",
        sa.Column("last_indexed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "cti_articles",
        sa.Column("embed_error", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("cti_articles", "embed_error")
    op.drop_column("cti_articles", "last_indexed_at")
    op.drop_column("cti_articles", "vector_dimension")
    op.drop_column("cti_articles", "embedding_text_version")
    op.drop_column("cti_articles", "embedding_text_hash")
    op.drop_column("cti_articles", "embedding_model")
