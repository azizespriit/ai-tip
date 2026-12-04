"""Ingestion job query handlers."""

from __future__ import annotations

from uuid import UUID

from app.slices.cti.schemas import IngestionJobListResponse, IngestionJobResponse
from app.slices.cti.services.query import IngestionJobQueryService


def list_jobs(
    service: IngestionJobQueryService,
    *,
    limit: int = 50,
    source_id: UUID | None = None,
) -> IngestionJobListResponse:
    jobs = service.list_jobs(limit=limit, source_id=source_id)
    return IngestionJobListResponse(items=[IngestionJobResponse.model_validate(job) for job in jobs])
