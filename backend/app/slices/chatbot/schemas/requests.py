"""Request schemas for chatbot endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CreateSessionRequest(BaseModel):
    title: str | None = Field(default=None, max_length=255)


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=12000)
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=128)
