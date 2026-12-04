"""Pydantic schemas for IOC APIs."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class IOCItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    article_id: UUID
    ioc_type: str
    value: str
    context: str | None
    extraction_method: str
    is_whitelisted: bool
    confidence: float | None
    first_seen_at: datetime
    last_seen_at: datetime


class IOCListResponse(BaseModel):
    items: list[IOCItemResponse]
    total: int
    page: int
    page_size: int
    pages: int


class IOCStatsResponse(BaseModel):
    total: int
    by_type: dict[str, int]


class ThreatEntityResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    id: UUID
    article_id: UUID
    entity_type: str
    value: str
    confidence: float
    extraction_model: str
    model_version: str | None = None


class ThreatEntityListResponse(BaseModel):
    items: list[ThreatEntityResponse]
    total: int
    page: int
    page_size: int
    pages: int


class IOCWhitelistToggleResponse(BaseModel):
    id: UUID
    is_whitelisted: bool
