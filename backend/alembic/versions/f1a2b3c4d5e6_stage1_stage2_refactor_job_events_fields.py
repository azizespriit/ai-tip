"""Stage 1+2 refactor: job events, article fields, artifact fingerprint

Revision ID: f1a2b3c4d5e6
Revises: d4e5f6a7b8c9
Create Date: 2025-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers, used by Alembic.
revision = "f1a2b3c4d5e6"
down_revision = "d4e5f6a7b8c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create ingestion_job_events table
    op.create_table(
        "ingestion_job_events",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("job_id", UUID(as_uuid=True), sa.ForeignKey("ingestion_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("article_id", UUID(as_uuid=True), nullable=True),
        sa.Column("artifact_id", UUID(as_uuid=True), nullable=True),
        sa.Column("event_kind", sa.String(32), nullable=False),
        sa.Column("stage", sa.String(16), nullable=False),
        sa.Column("decision", sa.String(32), nullable=True),
        sa.Column("reason", sa.String(255), nullable=True),
        sa.Column("metadata_json", JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )
    op.create_index("ix_ingestion_job_events_job_id", "ingestion_job_events", ["job_id"])
    op.create_index("ix_ingestion_job_events_article_id", "ingestion_job_events", ["article_id"])
    op.create_index("ix_ingestion_job_events_artifact_id", "ingestion_job_events", ["artifact_id"])
    op.create_index("ix_ingestion_job_events_created_at", "ingestion_job_events", ["created_at"])

    # 2. Add new columns to cti_articles
    op.add_column("cti_articles", sa.Column("canonical_title", sa.String(512), nullable=True))
    op.add_column("cti_articles", sa.Column("canonical_summary", sa.Text(), nullable=True))
    op.add_column("cti_articles", sa.Column("canonical_analysis_text", sa.Text(), nullable=True))
    op.add_column("cti_articles", sa.Column("language_confidence", sa.Float(), nullable=True))
    op.add_column("cti_articles", sa.Column("quality_composite_score", sa.Float(), nullable=True))
    op.add_column("cti_articles", sa.Column("extraction_method", sa.String(32), nullable=True))
    op.add_column("cti_articles", sa.Column("degradation_reasons", JSONB, nullable=True))
    op.add_column("cti_articles", sa.Column("rejection_reason", sa.String(128), nullable=True))
    op.add_column("cti_articles", sa.Column("content_simhash", sa.String(64), nullable=True))

    # 3. Add raw_fingerprint to cti_raw_artifacts
    op.add_column("cti_raw_artifacts", sa.Column("raw_fingerprint", sa.String(64), nullable=True))
    op.create_index("ix_cti_raw_artifacts_raw_fingerprint", "cti_raw_artifacts", ["raw_fingerprint"])


def downgrade() -> None:
    op.drop_index("ix_cti_raw_artifacts_raw_fingerprint", table_name="cti_raw_artifacts")
    op.drop_column("cti_raw_artifacts", "raw_fingerprint")

    op.drop_column("cti_articles", "content_simhash")
    op.drop_column("cti_articles", "rejection_reason")
    op.drop_column("cti_articles", "degradation_reasons")
    op.drop_column("cti_articles", "extraction_method")
    op.drop_column("cti_articles", "quality_composite_score")
    op.drop_column("cti_articles", "language_confidence")
    op.drop_column("cti_articles", "canonical_analysis_text")
    op.drop_column("cti_articles", "canonical_summary")
    op.drop_column("cti_articles", "canonical_title")

    op.drop_table("ingestion_job_events")
