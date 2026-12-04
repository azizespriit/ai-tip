"""SQLAlchemy schema for IOC slice."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import EXTRACTION_METHOD_ENUM, IOC_TYPE_ENUM


class Ioc(Base):
    __tablename__ = "iocs"
    __table_args__ = (
        sa.UniqueConstraint("article_id", "ioc_type", "value"),
        sa.Index("ix_iocs_article_id", "article_id"),
        sa.Index("ix_iocs_type", "ioc_type"),
        sa.Index("ix_iocs_value", "value"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    article_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("cti_articles.id", ondelete="CASCADE"), nullable=False
    )
    ioc_type: Mapped[str] = mapped_column(IOC_TYPE_ENUM, nullable=False)
    value: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    context: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    extraction_method: Mapped[str] = mapped_column(
        EXTRACTION_METHOD_ENUM,
        nullable=False,
        server_default=sa.text("'regex'"),
    )
    confidence: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
    is_whitelisted: Mapped[bool] = mapped_column(
        sa.Boolean(),
        nullable=False,
        server_default=sa.text("false"),
    )
    first_seen_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
    last_seen_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )

