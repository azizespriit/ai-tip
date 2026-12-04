"""Source handler functions."""

from __future__ import annotations

from uuid import UUID

from app.slices.cti.schemas import SourceCreateRequest, SourceListResponse, SourceResponse, SourceUpdateRequest
from app.slices.cti.services.query import SourceManagementService


def list_sources(service: SourceManagementService) -> SourceListResponse:
    sources = service.list_sources()
    return SourceListResponse(items=[SourceResponse.model_validate(item) for item in sources])


def create_source(payload: SourceCreateRequest, service: SourceManagementService) -> SourceResponse:
    source = service.create_source(payload)
    return SourceResponse.model_validate(source)


def update_source(source_id: UUID, payload: SourceUpdateRequest, service: SourceManagementService) -> SourceResponse:
    source = service.update_source(source_id, payload)
    return SourceResponse.model_validate(source)


def delete_source(source_id: UUID, service: SourceManagementService) -> dict:
    service.delete_source(source_id)
    return {"message": "Source deleted"}
