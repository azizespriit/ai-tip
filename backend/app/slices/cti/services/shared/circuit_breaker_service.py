"""Circuit-breaker wrapper around source health service."""

from __future__ import annotations

from app.slices.cti.services.fetch.source_health_service import SourceHealthService


class CircuitBreakerService:
    def __init__(self, source_health_service: SourceHealthService) -> None:
        self.source_health_service = source_health_service

    def is_open(self, source_id: str) -> bool:
        return self.source_health_service.is_circuit_open(source_id)

    def record_success(self, source_id: str) -> None:
        self.source_health_service.record_success(source_id)

    def record_failure(self, source_id: str) -> int:
        return self.source_health_service.record_failure(source_id)
