"""cti stage1 raw artifacts and canonical fetch

Revision ID: dee88ef52986
Revises: c9f6a41f2d11
Create Date: 2026-03-29 11:13:14.952970
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "dee88ef52986"
down_revision: Union[str, None] = "c9f6a41f2d11"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE article_status ADD VALUE IF NOT EXISTS 'extracted'")
    op.execute("ALTER TYPE article_status ADD VALUE IF NOT EXISTS 'rejected'")

    op.add_column("cti_articles", sa.Column("canonical_url", sa.String(length=2048), nullable=True))
    op.add_column("cti_articles", sa.Column("source_item_id", sa.String(length=255), nullable=True))
    op.execute("UPDATE cti_articles SET canonical_url = url WHERE canonical_url IS NULL")
    op.alter_column("cti_articles", "canonical_url", existing_type=sa.String(length=2048), nullable=False)
    op.alter_column("cti_articles", "content_hash", existing_type=sa.VARCHAR(length=64), nullable=True)
    op.drop_constraint("uq_cti_articles_url", "cti_articles", type_="unique")
    op.create_index("ix_cti_articles_canonical_url", "cti_articles", ["canonical_url"], unique=False)
    op.create_unique_constraint("uq_cti_articles_canonical_url", "cti_articles", ["canonical_url"])

    op.add_column(
        "ingestion_jobs",
        sa.Column("articles_fetched", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )

    op.create_table(
        "cti_raw_artifacts",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("source_id", sa.UUID(), nullable=False),
        sa.Column("ingestion_job_id", sa.UUID(), nullable=True),
        sa.Column("article_id", sa.UUID(), nullable=True),
        sa.Column(
            "source_type",
            postgresql.ENUM("rss", "api", "manual", name="source_type", create_type=False),
            nullable=False,
        ),
        sa.Column("source_name", sa.String(length=255), nullable=False),
        sa.Column("source_item_id", sa.String(length=255), nullable=True),
        sa.Column("raw_url", sa.String(length=2048), nullable=True),
        sa.Column("canonical_url", sa.String(length=2048), nullable=True),
        sa.Column("title", sa.String(length=1024), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("raw_content", sa.Text(), nullable=True),
        sa.Column("raw_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("content_type", sa.String(length=128), nullable=True),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.Column("fetch_status", sa.String(length=24), nullable=False),
        sa.Column("rejection_reason", sa.String(length=128), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("dispatch_to_stage2", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.CheckConstraint(
            "fetch_status IN ('success','failed','rejected','skipped')",
            name=op.f("ck_cti_raw_artifacts_fetch_status_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["article_id"],
            ["cti_articles.id"],
            name=op.f("fk_cti_raw_artifacts_article_id_cti_articles"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_job_id"],
            ["ingestion_jobs.id"],
            name=op.f("fk_cti_raw_artifacts_ingestion_job_id_ingestion_jobs"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["cti_sources.id"],
            name=op.f("fk_cti_raw_artifacts_source_id_cti_sources"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cti_raw_artifacts")),
    )
    op.create_index("ix_cti_raw_artifacts_article_id", "cti_raw_artifacts", ["article_id"], unique=False)
    op.create_index("ix_cti_raw_artifacts_canonical_url", "cti_raw_artifacts", ["canonical_url"], unique=False)
    op.create_index("ix_cti_raw_artifacts_fetched_at", "cti_raw_artifacts", ["fetched_at"], unique=False)
    op.create_index("ix_cti_raw_artifacts_job_id", "cti_raw_artifacts", ["ingestion_job_id"], unique=False)
    op.create_index("ix_cti_raw_artifacts_source_id", "cti_raw_artifacts", ["source_id"], unique=False)
    op.create_index(
        "ix_cti_raw_artifacts_source_item_unique",
        "cti_raw_artifacts",
        ["source_id", "source_item_id"],
        unique=True,
        postgresql_where=sa.text("source_item_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_cti_raw_artifacts_source_item_unique", table_name="cti_raw_artifacts")
    op.drop_index("ix_cti_raw_artifacts_source_id", table_name="cti_raw_artifacts")
    op.drop_index("ix_cti_raw_artifacts_job_id", table_name="cti_raw_artifacts")
    op.drop_index("ix_cti_raw_artifacts_fetched_at", table_name="cti_raw_artifacts")
    op.drop_index("ix_cti_raw_artifacts_canonical_url", table_name="cti_raw_artifacts")
    op.drop_index("ix_cti_raw_artifacts_article_id", table_name="cti_raw_artifacts")
    op.drop_table("cti_raw_artifacts")

    op.drop_column("ingestion_jobs", "articles_fetched")

    op.drop_constraint("uq_cti_articles_canonical_url", "cti_articles", type_="unique")
    op.drop_index("ix_cti_articles_canonical_url", table_name="cti_articles")
    op.create_unique_constraint("uq_cti_articles_url", "cti_articles", ["url"])
    op.alter_column("cti_articles", "content_hash", existing_type=sa.VARCHAR(length=64), nullable=False)
    op.drop_column("cti_articles", "source_item_id")
    op.drop_column("cti_articles", "canonical_url")
    # Enum values "extracted" and "rejected" are left in-place (PostgreSQL enum values are not safely removable).
