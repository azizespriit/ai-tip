"""Service for CTI ingestion job queries."""

from __future__ import annotations

from uuid import UUID

from app.slices.cti.repositories import IngestionJobRepository


class IngestionJobQueryService:
    def __init__(self, repository: IngestionJobRepository) -> None:
        self.repository = repository

    def list_jobs(self, *, limit: int = 50, source_id: UUID | None = None):
        return self.repository.list_jobs(limit=limit, source_id=source_id)
