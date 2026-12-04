"""Service for CTI source CRUD operations."""

from __future__ import annotations

from uuid import UUID

from app.slices.cti.exceptions import InvalidApiSubtypeError, SourceNameConflictError, SourceNotFoundError
from app.slices.cti.repositories import SourceRepository
from app.slices.cti.schemas import SourceCreateRequest, SourceUpdateRequest


class SourceManagementService:
    def __init__(self, repository: SourceRepository) -> None:
        self.repository = repository

    def list_sources(self):
        return self.repository.list_sources()

    def _validate_source_contract(self, *, source_type: str, api_subtype: str | None) -> None:
        if source_type == "api":
            if api_subtype not in {"kev", "epss"}:
                raise InvalidApiSubtypeError("API sources must declare api_subtype as 'kev' or 'epss'")
            return
        if api_subtype is not None:
            raise InvalidApiSubtypeError("Only API sources may define api_subtype")

    def create_source(self, payload: SourceCreateRequest):
        if self.repository.get_source_by_name(payload.name):
            raise SourceNameConflictError()
        self._validate_source_contract(source_type=payload.source_type, api_subtype=payload.api_subtype)
        return self.repository.create_source(
            name=payload.name,
            source_type=payload.source_type,
            api_subtype=payload.api_subtype,
            url=payload.url,
            trust_level=payload.trust_level,
            fetch_interval=payload.fetch_interval,
            is_active=payload.is_active,
        )

    def update_source(self, source_id: UUID, payload: SourceUpdateRequest):
        source = self.repository.get_source_by_id(source_id)
        if source is None:
            raise SourceNotFoundError()
        if payload.name and payload.name != source.name:
            existing = self.repository.get_source_by_name(payload.name)
            if existing is not None:
                raise SourceNameConflictError()
        resolved_source_type = payload.source_type or source.source_type
        resolved_api_subtype = payload.api_subtype if payload.api_subtype is not None else source.api_subtype
        if resolved_source_type != "api":
            resolved_api_subtype = None
        self._validate_source_contract(source_type=resolved_source_type, api_subtype=resolved_api_subtype)
        return self.repository.update_source(
            source,
            name=payload.name,
            source_type=payload.source_type,
            api_subtype=resolved_api_subtype,
            url=payload.url,
            trust_level=payload.trust_level,
            fetch_interval=payload.fetch_interval,
            is_active=payload.is_active,
        )

    def delete_source(self, source_id: UUID) -> None:
        source = self.repository.get_source_by_id(source_id)
        if source is None:
            raise SourceNotFoundError()
        self.repository.delete_source(source)
