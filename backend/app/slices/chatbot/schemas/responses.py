"""Response schemas for chatbot endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.common.pagination import PageMeta


class SourceReference(BaseModel):
    chunk_index: int
    document_id: UUID | None = None
    section: str | None = None
    page: int | None = None
    retrieval_score: float | None = None
    lexical_score: float | None = None
    fusion_score: float | None = None
    rerank_score: float | None = None


class ChatSessionResponse(BaseModel):
    session_id: UUID
    title: str | None = None
    message_count: int
    document_id: UUID | None = None
    created_at: datetime
    updated_at: datetime


class ChatSessionListResponse(BaseModel):
    items: list[ChatSessionResponse]
    meta: PageMeta


class ChatMessageResponse(BaseModel):
    message_id: UUID
    role: Literal["user", "assistant"]
    status: Literal["pending", "in_progress", "completed", "failed"] = "completed"
    content: str
    sources: list[SourceReference] = Field(default_factory=list)
    run_id: UUID | None = None
    failure_code: str | None = None
    refusal_code: str | None = None
    reasoning_mode: str | None = None
    latency_ms: int | None = None
    created_at: datetime


class ChatMessageListResponse(BaseModel):
    items: list[ChatMessageResponse]
    meta: PageMeta


class DeleteSessionResponse(BaseModel):
    message: str
