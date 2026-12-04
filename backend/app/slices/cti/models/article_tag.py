"""SQLAlchemy schema for CTI article classification tags."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class CtiArticleTag(Base):
    __tablename__ = "cti_article_tags"
    __table_args__ = (
        sa.UniqueConstraint("article_id", "label"),
        sa.Index("ix_cti_article_tags_article", "article_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    article_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("cti_articles.id", ondelete="CASCADE"), nullable=False
    )
    label: Mapped[str] = mapped_column(sa.String(100), nullable=False)
    score: Mapped[float] = mapped_column(sa.Float(), nullable=False)
    taxonomy_family: Mapped[str | None] = mapped_column(sa.String(30), nullable=True)
    rank: Mapped[int | None] = mapped_column(sa.SmallInteger(), nullable=True)
    classification_model: Mapped[str] = mapped_column(
        sa.String(255),
        nullable=False,
        server_default=sa.text("'mdeberta-xnli'"),
    )
