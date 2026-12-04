"""SQLAlchemy schema for article ATT&CK mappings."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class CtiArticleAttackTechnique(Base):
    __tablename__ = "cti_article_attack_techniques"
    __table_args__ = (
        sa.UniqueConstraint("article_id", "technique_id"),
        sa.Index("ix_cti_article_attack_article", "article_id"),
        sa.CheckConstraint(
            "mapping_method IS NULL OR mapping_method IN "
            "('smet_semantic','keyword_evidence','keyword_fallback','manual')",
            name="attack_mapping_method_allowed",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    article_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("cti_articles.id", ondelete="CASCADE"), nullable=False
    )
    technique_id: Mapped[str] = mapped_column(sa.String(20), nullable=False)
    technique_name: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    matched_keyword: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    mapping_method: Mapped[str | None] = mapped_column(sa.String(32), nullable=True)
    evidence_span: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    confidence: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
    evidence_snippets: Mapped[dict | None] = mapped_column(sa.JSON(), nullable=True)
    supporting_span_count: Mapped[int | None] = mapped_column(sa.SmallInteger(), nullable=True)
    source_model: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
    attack_version: Mapped[str | None] = mapped_column(sa.String(20), nullable=True)
