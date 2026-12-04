"""SQLAlchemy schema for pipeline dead-letter queue."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class PipelineDeadLetter(Base):
    __tablename__ = "pipeline_dead_letters"
    __table_args__ = (
        sa.Index("ix_dlq_article_id", "article_id"),
        sa.Index("ix_dlq_stage", "stage"),
        sa.Index("ix_dlq_resolved", "resolved"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    article_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("cti_articles.id", ondelete="SET NULL"),
        nullable=True,
    )
    stage: Mapped[str] = mapped_column(sa.String(20), nullable=False)
    error_type: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    error_message: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    payload_json: Mapped[dict | None] = mapped_column(JSONB(), nullable=True)
    retry_count: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default=sa.text("0"))
    last_retried_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    resolved: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("false"))
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
