"""Ingestion job schemas for Stage-1 trigger APIs."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class IngestTriggerRequest(BaseModel):
    source_id: UUID | None = None


class IngestTriggerResponse(BaseModel):
    message: str
    enqueued_sources: int
    source_ids: list[UUID]


class IngestionJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID | None
    status: str
    job_type: str
    articles_fetched: int
    articles_processed: int
    articles_failed: int
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class IngestionJobListResponse(BaseModel):
    items: list[IngestionJobResponse]
