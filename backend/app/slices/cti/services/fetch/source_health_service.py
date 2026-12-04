"""Per-source health and circuit state helpers."""

from __future__ import annotations

from datetime import UTC, datetime

from app.core.config import settings
from app.core.infrastructure.cache.redis_client import redis_client
from app.slices.cti.constants import CIRCUIT_KEY_FAILURES, CIRCUIT_KEY_OPEN_UNTIL


class SourceHealthService:
    def _failures_key(self, source_id: str) -> str:
        return CIRCUIT_KEY_FAILURES.format(source_id=source_id)

    def _open_until_key(self, source_id: str) -> str:
        return CIRCUIT_KEY_OPEN_UNTIL.format(source_id=source_id)

    def is_circuit_open(self, source_id: str, *, now: datetime | None = None) -> bool:
        now_epoch = int((now or datetime.now(UTC)).timestamp())
        value = redis_client.get(self._open_until_key(source_id))
        if value is None:
            return False
        try:
            open_until = int(value)
        except (TypeError, ValueError):
            return False
        return open_until > now_epoch

    def record_success(self, source_id: str) -> None:
        redis_client.delete(self._failures_key(source_id))
        redis_client.delete(self._open_until_key(source_id))

    def record_failure(self, source_id: str) -> int:
        failures_key = self._failures_key(source_id)
        current_failures = redis_client.incr(failures_key)
        redis_client.expire(failures_key, settings.cti_circuit_open_seconds)

        if current_failures >= settings.cti_circuit_failure_threshold:
            open_until = int(datetime.now(UTC).timestamp()) + settings.cti_circuit_open_seconds
            open_key = self._open_until_key(source_id)
            redis_client.set(open_key, str(open_until), ex=settings.cti_circuit_open_seconds)
            redis_client.delete(failures_key)

        return int(current_failures)
