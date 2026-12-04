"""Pydantic schemas for scoring APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ScoreListQueryParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=200)
    severity_label: str | None = Field(default=None, pattern="^(critical|high|medium|low)$")
    user_id: UUID | None = None


class ScoreDetailQueryParams(BaseModel):
    refresh: bool = False
    user_id: UUID | None = None


class ScoreBatchQueryParams(BaseModel):
    article_ids: list[UUID] = Field(default_factory=list)
    refresh: bool = False
    user_id: UUID | None = None


class ScoreDistributionQueryParams(BaseModel):
    user_id: UUID | None = None


class ScoreRecalculateQueryParams(BaseModel):
    user_id: UUID | None = None


class ThreatScoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    article_id: UUID
    user_id: UUID
    relevance_score: float
    risk_score: float
    severity_label: str
    score_explanation: str | None
    score_breakdown: dict[str, Any]
    computed_at: datetime | None


class ArchitectureMatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    score_id: UUID
    asset_id: UUID | None
    zone_name: str | None
    asset_name: str | None
    match_type: str
    confidence: float
    matched_text: str | None


class ThreatScoreWithMatchesResponse(BaseModel):
    score: ThreatScoreResponse
    matches: list[ArchitectureMatchResponse]


class ThreatScoreListResponse(BaseModel):
    items: list[ThreatScoreResponse]
    total: int
    page: int
    page_size: int
    pages: int


class ThreatScoreBatchResponse(BaseModel):
    requested: int
    returned: int
    missing_article_ids: list[UUID]
    items: list[ThreatScoreWithMatchesResponse]


class ThreatScoreExplanationResponse(BaseModel):
    article_id: UUID
    user_id: UUID
    relevance_score: float
    risk_score: float
    severity_label: str
    computed_at: datetime | None
    score_explanation: str | None
    score_breakdown: dict[str, Any]
    architecture_matches: list[ArchitectureMatchResponse]


class SeverityDistributionResponse(BaseModel):
    critical: int
    high: int
    medium: int
    low: int


class RecalculateScoresResponse(BaseModel):
    message: str
