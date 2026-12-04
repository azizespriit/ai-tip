"""SQLAlchemy schema for CTI articles."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import ARTICLE_STATUS_ENUM


class CtiArticle(Base):
    __tablename__ = "cti_articles"
    __table_args__ = (
        sa.Index("ix_cti_articles_source_id", "source_id"),
        sa.Index("ix_cti_articles_published", "published_at"),
        sa.Index("ix_cti_articles_status", "status"),
        sa.Index("ix_cti_articles_canonical_url", "canonical_url"),
        sa.UniqueConstraint("canonical_url", name="uq_cti_articles_canonical_url"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("cti_sources.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(sa.String(1024), nullable=False)
    url: Mapped[str] = mapped_column(sa.String(2048), nullable=False)
    canonical_url: Mapped[str] = mapped_column(sa.String(2048), nullable=False)
    source_item_id: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    content_hash: Mapped[str | None] = mapped_column(sa.String(64), nullable=True, unique=True)
    raw_content: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    cleaned_content: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    published_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    fetched_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
    status: Mapped[str] = mapped_column(
        ARTICLE_STATUS_ENUM,
        nullable=False,
        server_default=sa.text("'raw'"),
    )
    language: Mapped[str | None] = mapped_column(sa.String(10), nullable=True)
    word_count: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    paragraph_count: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    content_kind: Mapped[str | None] = mapped_column(sa.String(30), nullable=True)
    is_probably_truncated: Mapped[bool | None] = mapped_column(sa.Boolean(), nullable=True)
    cti_keyword_density: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
    usability_decision: Mapped[str | None] = mapped_column(sa.String(20), nullable=True)
    clean_error: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    cleaner_provenance: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    # v2 fields — canonical text, extraction provenance, quality composite
    canonical_title: Mapped[str | None] = mapped_column(sa.String(512), nullable=True)
    canonical_summary: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    canonical_analysis_text: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    language_confidence: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
    quality_composite_score: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
    extraction_method: Mapped[str | None] = mapped_column(sa.String(32), nullable=True)
    degradation_reasons: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(sa.String(128), nullable=True)
    content_simhash: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    qdrant_point_id: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(sa.String(128), nullable=True)
    embedding_text_hash: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    embedding_text_version: Mapped[str | None] = mapped_column(sa.String(16), nullable=True)
    vector_dimension: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    last_indexed_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    embed_error: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
