"""SQLAlchemy schema for chatbot slice."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import CHAT_MESSAGE_STATUS_ENUM, CHAT_ROLE_ENUM


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    __table_args__ = (
        sa.CheckConstraint("message_count >= 0", name="message_count_non_negative"),
        sa.Index("ix_chat_sessions_user", "user_id"),
        sa.Index("ix_chat_sessions_updated", "updated_at"),
        sa.Index("ix_chat_sessions_document", "document_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("architecture_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    document_hash: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    title: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    message_count: Mapped[int] = mapped_column(
        sa.Integer(), nullable=False, server_default=sa.text("0")
    )
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        sa.Index("ix_chat_messages_session", "session_id"),
        sa.Index("ix_chat_messages_created", "created_at"),
        sa.Index("ix_chat_messages_session_created", "session_id", "created_at"),
        sa.Index("ix_chat_messages_status", "status"),
        sa.UniqueConstraint("session_id", "idempotency_key", name="uq_chat_messages_session_idempotency"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(CHAT_ROLE_ENUM, nullable=False)
    status: Mapped[str] = mapped_column(
        CHAT_MESSAGE_STATUS_ENUM,
        nullable=False,
        server_default=sa.text("'completed'"),
    )
    content: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(sa.String(128), nullable=True)
    run_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    model_name: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
    input_tokens: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    failure_code: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    sources_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    retrieval_trace_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    token_count: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
