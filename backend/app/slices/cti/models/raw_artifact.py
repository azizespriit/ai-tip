"""SQLAlchemy schema for immutable Stage-1 raw artifacts."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import SOURCE_TYPE_ENUM


class CtiRawArtifact(Base):
    __tablename__ = "cti_raw_artifacts"
    __table_args__ = (
        sa.Index("ix_cti_raw_artifacts_source_id", "source_id"),
        sa.Index("ix_cti_raw_artifacts_job_id", "ingestion_job_id"),
        sa.Index("ix_cti_raw_artifacts_article_id", "article_id"),
        sa.Index("ix_cti_raw_artifacts_fetched_at", "fetched_at"),
        sa.Index("ix_cti_raw_artifacts_canonical_url", "canonical_url"),
        sa.Index(
            "ix_cti_raw_artifacts_source_item_unique",
            "source_id",
            "source_item_id",
            unique=True,
            postgresql_where=sa.text("source_item_id IS NOT NULL"),
        ),
        sa.CheckConstraint(
            "fetch_status IN ('success','failed','rejected','skipped')",
            name="fetch_status_allowed",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("cti_sources.id", ondelete="CASCADE"), nullable=False
    )
    ingestion_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("ingestion_jobs.id", ondelete="SET NULL"), nullable=True
    )
    article_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("cti_articles.id", ondelete="SET NULL"), nullable=True
    )
    source_type: Mapped[str] = mapped_column(SOURCE_TYPE_ENUM, nullable=False)
    source_name: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    source_item_id: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    raw_url: Mapped[str | None] = mapped_column(sa.String(2048), nullable=True)
    canonical_url: Mapped[str | None] = mapped_column(sa.String(2048), nullable=True)
    title: Mapped[str | None] = mapped_column(sa.String(1024), nullable=True)
    summary: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    raw_content: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    raw_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    content_type: Mapped[str | None] = mapped_column(sa.String(128), nullable=True)
    http_status: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    fetched_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
    fetch_status: Mapped[str] = mapped_column(sa.String(24), nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(sa.String(128), nullable=True)
    raw_fingerprint: Mapped[str | None] = mapped_column(sa.String(64), nullable=True, index=True)
    error_message: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    dispatch_to_stage2: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("false"))
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
