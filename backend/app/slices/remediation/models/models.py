"""SQLAlchemy schema for remediation slice."""

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import LLM_GENERATION_STATUS_ENUM, LLM_GENERATION_TYPE_ENUM


class Remediation(Base):
    __tablename__ = "remediations"
    __table_args__ = (
        sa.UniqueConstraint("article_id", "user_id"),
        sa.Index("ix_remediations_article_user", "article_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    article_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("cti_articles.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    content: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    confidence: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
    is_edited: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("false"))
    prompt_version: Mapped[str] = mapped_column(sa.String(30), nullable=False)
    model_name: Mapped[str] = mapped_column(sa.String(100), nullable=False)
    generated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )


class LlmGeneration(Base):
    __tablename__ = "llm_generations"
    __table_args__ = (
        sa.Index("ix_llm_generations_type", "generation_type"),
        sa.Index("ix_llm_generations_created", "created_at"),
        sa.Index("ix_llm_generations_user", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    generation_type: Mapped[str] = mapped_column(LLM_GENERATION_TYPE_ENUM, nullable=False)
    model_name: Mapped[str] = mapped_column(sa.String(100), nullable=False)
    prompt_version: Mapped[str | None] = mapped_column(sa.String(30), nullable=True)
    input_tokens: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    status: Mapped[str] = mapped_column(
        LLM_GENERATION_STATUS_ENUM,
        nullable=False,
        server_default=sa.text("'success'"),
    )
    error_message: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reference_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
