"""SQLAlchemy schema for extracted threat entities."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class ThreatEntity(Base):
    __tablename__ = "threat_entities"
    __table_args__ = (
        sa.UniqueConstraint("article_id", "entity_type", "value"),
        sa.Index("ix_threat_entities_article", "article_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    article_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("cti_articles.id", ondelete="CASCADE"), nullable=False
    )
    entity_type: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    value: Mapped[str] = mapped_column(sa.String(512), nullable=False)
    normalized_value: Mapped[str | None] = mapped_column(sa.String(512), nullable=True)
    confidence: Mapped[float] = mapped_column(sa.Float(), nullable=False)
    extraction_model: Mapped[str] = mapped_column(
        sa.String(50),
        nullable=False,
        server_default=sa.text("'SecureBERT-2.0'"),
    )
    status: Mapped[str | None] = mapped_column(sa.String(20), nullable=True)
    evidence_text: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    span_start: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    span_end: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
