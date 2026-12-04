"""P0 reliability: heartbeat, retry_count, dead-letter table, missing indexes.

Revision ID: b8f2a3c7d9e1
Revises: 35cc8abd66ec
Create Date: 2026-04-05
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = "b8f2a3c7d9e1"
down_revision = "35cc8abd66ec"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── ingestion_jobs: heartbeat + retry tracking ──
    op.add_column(
        "ingestion_jobs",
        sa.Column("heartbeat_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "ingestion_jobs",
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.create_index("ix_ingestion_jobs_heartbeat", "ingestion_jobs", ["heartbeat_at"])

    # ── pipeline_dead_letters table ──
    op.create_table(
        "pipeline_dead_letters",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("article_id", UUID(as_uuid=True), sa.ForeignKey("cti_articles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("stage", sa.String(20), nullable=False),
        sa.Column("error_type", sa.String(128), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("payload_json", JSONB(), nullable=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_retried_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )
    op.create_index("ix_dlq_article_id", "pipeline_dead_letters", ["article_id"])
    op.create_index("ix_dlq_stage", "pipeline_dead_letters", ["stage"])
    op.create_index("ix_dlq_resolved", "pipeline_dead_letters", ["resolved"])

    # ── Missing indexes from audit ──
    op.create_index("ix_cti_articles_embedding_model", "cti_articles", ["embedding_model"])
    op.create_index("ix_cti_articles_usability_decision", "cti_articles", ["usability_decision"])
    op.create_index("ix_threat_entities_entity_type", "threat_entities", ["entity_type"])
    op.create_index("ix_cti_article_tags_label", "cti_article_tags", ["label"])
    op.create_index("ix_cti_article_tags_taxonomy", "cti_article_tags", ["taxonomy_family"])

    # ── Status transition trigger ──
    op.execute("""
        CREATE OR REPLACE FUNCTION validate_article_status_transition()
        RETURNS TRIGGER AS $$
        BEGIN
            IF OLD.status = NEW.status THEN RETURN NEW; END IF;
            IF OLD.status = 'raw'       AND NEW.status NOT IN ('cleaned','rejected','failed') THEN
                RAISE EXCEPTION 'Invalid article status transition: % -> %', OLD.status, NEW.status;
            END IF;
            IF OLD.status = 'cleaned'   AND NEW.status NOT IN ('extracted','rejected','failed') THEN
                RAISE EXCEPTION 'Invalid article status transition: % -> %', OLD.status, NEW.status;
            END IF;
            IF OLD.status = 'extracted' AND NEW.status NOT IN ('enriched','failed') THEN
                RAISE EXCEPTION 'Invalid article status transition: % -> %', OLD.status, NEW.status;
            END IF;
            IF OLD.status = 'enriched'  AND NEW.status NOT IN ('embedded','failed') THEN
                RAISE EXCEPTION 'Invalid article status transition: % -> %', OLD.status, NEW.status;
            END IF;
            IF OLD.status = 'embedded'  AND NEW.status NOT IN ('embedded') THEN
                RAISE EXCEPTION 'Invalid article status transition: % -> %', OLD.status, NEW.status;
            END IF;
            IF OLD.status = 'failed'    AND NEW.status NOT IN ('raw','cleaned') THEN
                RAISE EXCEPTION 'Invalid article status transition: % -> %', OLD.status, NEW.status;
            END IF;
            IF OLD.status = 'rejected'  AND NEW.status NOT IN ('raw') THEN
                RAISE EXCEPTION 'Cannot transition from rejected status: % -> %', OLD.status, NEW.status;
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        DROP TRIGGER IF EXISTS trg_article_status_transition ON cti_articles;
        CREATE TRIGGER trg_article_status_transition
            BEFORE UPDATE OF status ON cti_articles
            FOR EACH ROW
            EXECUTE FUNCTION validate_article_status_transition();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_article_status_transition ON cti_articles;")
    op.execute("DROP FUNCTION IF EXISTS validate_article_status_transition();")

    op.drop_index("ix_cti_article_tags_taxonomy", table_name="cti_article_tags")
    op.drop_index("ix_cti_article_tags_label", table_name="cti_article_tags")
    op.drop_index("ix_threat_entities_entity_type", table_name="threat_entities")
    op.drop_index("ix_cti_articles_usability_decision", table_name="cti_articles")
    op.drop_index("ix_cti_articles_embedding_model", table_name="cti_articles")

    op.drop_index("ix_dlq_resolved", table_name="pipeline_dead_letters")
    op.drop_index("ix_dlq_stage", table_name="pipeline_dead_letters")
    op.drop_index("ix_dlq_article_id", table_name="pipeline_dead_letters")
    op.drop_table("pipeline_dead_letters")

    op.drop_index("ix_ingestion_jobs_heartbeat", table_name="ingestion_jobs")
    op.drop_column("ingestion_jobs", "retry_count")
    op.drop_column("ingestion_jobs", "heartbeat_at")
