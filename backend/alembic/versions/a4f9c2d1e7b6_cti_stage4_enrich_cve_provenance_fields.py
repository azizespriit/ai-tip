"""cti stage4 enrich cve provenance fields

Revision ID: a4f9c2d1e7b6
Revises: f1d3e7c4b2a1
Create Date: 2026-03-29 20:05:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "a4f9c2d1e7b6"
down_revision: Union[str, None] = "f1d3e7c4b2a1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "cves",
        sa.Column("cpe_matches", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "cves",
        sa.Column("nvd_provenance", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "cves",
        sa.Column("epss_provenance", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "cves",
        sa.Column("kev_provenance", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("cves", "kev_provenance")
    op.drop_column("cves", "epss_provenance")
    op.drop_column("cves", "nvd_provenance")
    op.drop_column("cves", "cpe_matches")
