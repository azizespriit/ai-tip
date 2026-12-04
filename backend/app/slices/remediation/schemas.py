"""Pydantic schemas for remediation APIs."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RemediationQualityFlagResponse(BaseModel):
    code: str
    severity: str
    detail: str


class RemediationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: UUID
    article_id: UUID
    user_id: UUID
    content: str
    confidence: float | None
    is_edited: bool
    prompt_version: str
    model_name: str
    generated_at: datetime
    updated_at: datetime
    needs_review: bool
    grounding_score: float | None
    quality_flags: list[RemediationQualityFlagResponse] | None = None
    evidence_payload: dict | None = None
    evidence_citations: list[str] | None = None


class RemediationUpdateRequest(BaseModel):
    content: str = Field(min_length=1)


class RemediationListItemResponse(BaseModel):
    id: UUID
    article_id: UUID
    user_id: UUID
    article_title: str
    article_url: str
    severity_label: str | None
    confidence: float | None
    is_edited: bool
    grounding_score: float | None
    needs_review: bool
    generated_at: datetime
    updated_at: datetime


class RemediationListResponse(BaseModel):
    items: list[RemediationListItemResponse]
    total: int
    page: int
    page_size: int
    pages: int
