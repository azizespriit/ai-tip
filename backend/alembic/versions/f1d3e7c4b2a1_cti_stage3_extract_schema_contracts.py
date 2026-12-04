"""cti stage3 extract schema contracts

Revision ID: f1d3e7c4b2a1
Revises: bc680c5d9d66
Create Date: 2026-03-29 16:20:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f1d3e7c4b2a1"
down_revision: Union[str, None] = "bc680c5d9d66"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE ingestion_job_type ADD VALUE IF NOT EXISTS 'extract'")

    op.add_column(
        "iocs",
        sa.Column("is_whitelisted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )

    op.add_column(
        "cti_article_attack_techniques",
        sa.Column("mapping_method", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "cti_article_attack_techniques",
        sa.Column("evidence_span", sa.Text(), nullable=True),
    )
    op.add_column(
        "cti_article_attack_techniques",
        sa.Column("confidence", sa.Float(), nullable=True),
    )
    op.create_check_constraint(
        "ck_cti_article_attack_techniques_attack_mapping_method_allowed",
        "cti_article_attack_techniques",
        "mapping_method IS NULL OR mapping_method IN ('evidence','keyword_fallback')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_cti_article_attack_techniques_attack_mapping_method_allowed",
        "cti_article_attack_techniques",
        type_="check",
    )
    op.drop_column("cti_article_attack_techniques", "confidence")
    op.drop_column("cti_article_attack_techniques", "evidence_span")
    op.drop_column("cti_article_attack_techniques", "mapping_method")
    op.drop_column("iocs", "is_whitelisted")
    # NOTE: enum value "extract" is intentionally left in ingestion_job_type.
