"""stage3 extract enhance models

Revision ID: a1b2c3d4e5f7
Revises: f1a2b3c4d5e6
Create Date: 2026-04-04 23:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f7"
down_revision: Union[str, None] = "f1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # -- threat_entities: add status, normalized_value, evidence_text, span_start, span_end --
    op.add_column("threat_entities", sa.Column("normalized_value", sa.String(512), nullable=True))
    op.add_column("threat_entities", sa.Column("status", sa.String(20), nullable=True))
    op.add_column("threat_entities", sa.Column("evidence_text", sa.Text(), nullable=True))
    op.add_column("threat_entities", sa.Column("span_start", sa.Integer(), nullable=True))
    op.add_column("threat_entities", sa.Column("span_end", sa.Integer(), nullable=True))

    # -- cti_article_tags: add taxonomy_family, rank --
    op.add_column("cti_article_tags", sa.Column("taxonomy_family", sa.String(30), nullable=True))
    op.add_column("cti_article_tags", sa.Column("rank", sa.SmallInteger(), nullable=True))

    # -- cti_article_attack_techniques: add new columns --
    op.add_column("cti_article_attack_techniques", sa.Column("evidence_snippets", sa.JSON(), nullable=True))
    op.add_column("cti_article_attack_techniques", sa.Column("supporting_span_count", sa.SmallInteger(), nullable=True))
    op.add_column("cti_article_attack_techniques", sa.Column("source_model", sa.String(100), nullable=True))
    op.add_column("cti_article_attack_techniques", sa.Column("attack_version", sa.String(20), nullable=True))

    # -- Replace CHECK constraint on mapping_method --
    # Drop all existing CHECK constraints on this table (auto-named by SQLAlchemy)
    from sqlalchemy import text as sa_text
    bind = op.get_bind()
    rows = bind.execute(sa_text(
        "SELECT conname FROM pg_constraint "
        "WHERE conrelid = 'cti_article_attack_techniques'::regclass "
        "AND contype = 'c'"
    )).fetchall()
    for (cname,) in rows:
        bind.execute(sa_text(f'ALTER TABLE cti_article_attack_techniques DROP CONSTRAINT "{cname}"'))

    # Migrate legacy mapping_method values to new vocabulary
    bind.execute(sa_text(
        "UPDATE cti_article_attack_techniques "
        "SET mapping_method = 'smet_semantic' "
        "WHERE mapping_method = 'evidence'"
    ))

    op.create_check_constraint(
        "attack_mapping_method_allowed",
        "cti_article_attack_techniques",
        "mapping_method IS NULL OR mapping_method IN "
        "('smet_semantic','keyword_evidence','keyword_fallback','manual')",
    )


def downgrade() -> None:
    # -- Restore old CHECK constraint --
    op.drop_constraint("attack_mapping_method_allowed", "cti_article_attack_techniques", type_="check")
    op.create_check_constraint(
        "attack_mapping_method_allowed",
        "cti_article_attack_techniques",
        "mapping_method IS NULL OR mapping_method IN ('evidence','keyword_fallback')",
    )

    # -- cti_article_attack_techniques: drop new columns --
    op.drop_column("cti_article_attack_techniques", "attack_version")
    op.drop_column("cti_article_attack_techniques", "source_model")
    op.drop_column("cti_article_attack_techniques", "supporting_span_count")
    op.drop_column("cti_article_attack_techniques", "evidence_snippets")

    # -- cti_article_tags: drop new columns --
    op.drop_column("cti_article_tags", "rank")
    op.drop_column("cti_article_tags", "taxonomy_family")

    # -- threat_entities: drop new columns --
    op.drop_column("threat_entities", "span_end")
    op.drop_column("threat_entities", "span_start")
    op.drop_column("threat_entities", "evidence_text")
    op.drop_column("threat_entities", "status")
    op.drop_column("threat_entities", "normalized_value")
