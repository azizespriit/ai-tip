"""Retry taxonomy and helper for Stage-5 embedding operations."""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import TypeVar

from app.core.config import settings

T = TypeVar("T")


class RetryableEmbeddingError(RuntimeError):
    """Transient embedding/upsert failure that should be retried."""


class TerminalEmbeddingError(RuntimeError):
    """Terminal embedding error that must not be retried."""


class EmbeddingRetryService:
    def __init__(
        self,
        *,
        max_attempts: int | None = None,
        base_seconds: float | None = None,
        max_seconds: float | None = None,
    ) -> None:
        self.max_attempts = max(max_attempts or settings.cti_fetch_retry_max_attempts, 1)
        self.base_seconds = max(base_seconds or settings.cti_fetch_retry_base_seconds, 0.1)
        self.max_seconds = max(max_seconds or settings.cti_fetch_retry_max_seconds, self.base_seconds)

    def run(self, action: Callable[[], T]) -> T:
        last_error: Exception | None = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return action()
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if not self._is_retryable(exc) or attempt >= self.max_attempts:
                    raise
                delay = min(self.base_seconds * (2 ** (attempt - 1)), self.max_seconds)
                jitter = random.uniform(0, delay * 0.2)
                time.sleep(delay + jitter)

        assert last_error is not None
        raise last_error

    def _is_retryable(self, exc: Exception) -> bool:
        if isinstance(exc, TerminalEmbeddingError):
            return False
        if isinstance(exc, RetryableEmbeddingError):
            return True
        return False
