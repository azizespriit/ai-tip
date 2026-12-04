"""cti stage2 clean article fields

Revision ID: bc680c5d9d66
Revises: be3e2c080d5b
Create Date: 2026-03-29 11:59:17.478870
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "bc680c5d9d66"
down_revision: Union[str, None] = "be3e2c080d5b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("cti_articles", sa.Column("paragraph_count", sa.Integer(), nullable=True))
    op.add_column("cti_articles", sa.Column("content_kind", sa.String(length=30), nullable=True))
    op.add_column("cti_articles", sa.Column("is_probably_truncated", sa.Boolean(), nullable=True))
    op.add_column("cti_articles", sa.Column("cti_keyword_density", sa.Float(), nullable=True))
    op.add_column("cti_articles", sa.Column("usability_decision", sa.String(length=20), nullable=True))
    op.add_column("cti_articles", sa.Column("clean_error", sa.Text(), nullable=True))
    op.add_column(
        "cti_articles",
        sa.Column("cleaner_provenance", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_check_constraint(
        "ck_cti_articles_usability_decision_allowed",
        "cti_articles",
        "usability_decision IS NULL OR usability_decision IN ('usable','degraded','rejected')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_cti_articles_usability_decision_allowed", "cti_articles", type_="check")
    op.drop_column("cti_articles", "cleaner_provenance")
    op.drop_column("cti_articles", "clean_error")
    op.drop_column("cti_articles", "usability_decision")
    op.drop_column("cti_articles", "cti_keyword_density")
    op.drop_column("cti_articles", "is_probably_truncated")
    op.drop_column("cti_articles", "content_kind")
    op.drop_column("cti_articles", "paragraph_count")
