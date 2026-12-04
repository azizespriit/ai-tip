"""Source eligibility selection for Stage-1 fetch."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.core.infrastructure.cache.redis_client import redis_client
from app.slices.cti.constants import LOCK_KEY_SOURCE
from app.slices.cti.models import CtiSource
from app.slices.cti.services.fetch.source_health_service import SourceHealthService


@dataclass(slots=True)
class EligibilityDecision:
    source: CtiSource
    eligible: bool
    reason: str | None = None


class SourceSchedulerService:
    def __init__(self, health_service: SourceHealthService) -> None:
        self.health_service = health_service

    def _is_source_locked(self, source_id: str) -> bool:
        return bool(redis_client.exists(LOCK_KEY_SOURCE.format(source_id=source_id)))

    def _is_due(self, source: CtiSource, now: datetime) -> bool:
        if source.last_fetched_at is None:
            return True
        next_due = source.last_fetched_at + timedelta(seconds=source.fetch_interval)
        return next_due <= now

    def check_source(self, source: CtiSource, *, now: datetime | None = None) -> EligibilityDecision:
        now_utc = (now or datetime.now(UTC)).astimezone(UTC)

        if not source.is_active:
            return EligibilityDecision(source=source, eligible=False, reason="inactive")
        if not self._is_due(source, now_utc):
            return EligibilityDecision(source=source, eligible=False, reason="not_due")
        if self.health_service.is_circuit_open(str(source.id), now=now_utc):
            return EligibilityDecision(source=source, eligible=False, reason="circuit_open")
        if self._is_source_locked(str(source.id)):
            return EligibilityDecision(source=source, eligible=False, reason="source_locked")
        return EligibilityDecision(source=source, eligible=True)

    def select_eligible_sources(self, sources: list[CtiSource], *, now: datetime | None = None) -> list[CtiSource]:
        selected: list[CtiSource] = []
        for source in sources:
            decision = self.check_source(source, now=now)
            if decision.eligible:
                selected.append(source)
        return selected
