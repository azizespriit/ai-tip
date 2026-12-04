"""Retry policy service for transient Stage-1 failures."""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import TypeVar

import httpx

from app.core.config import settings

T = TypeVar("T")


class TransientFetchError(RuntimeError):
    """Error that may succeed on retry."""


class TerminalFetchError(RuntimeError):
    """Error that must not be retried."""


TRANSIENT_HTTP_CODES = {408, 425, 429, 500, 502, 503, 504}


def is_transient_exception(exc: Exception) -> bool:
    if isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout, httpx.RemoteProtocolError)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in TRANSIENT_HTTP_CODES
    if isinstance(exc, TransientFetchError):
        return True
    if isinstance(exc, TerminalFetchError):
        return False
    return False


def run_with_retry(action: Callable[[], T]) -> T:
    attempts = max(settings.cti_fetch_retry_max_attempts, 1)
    base = max(settings.cti_fetch_retry_base_seconds, 0.1)
    max_delay = max(settings.cti_fetch_retry_max_seconds, base)

    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt >= attempts or not is_transient_exception(exc):
                raise

            delay = min(base * (2 ** (attempt - 1)), max_delay)
            jitter = random.uniform(0, delay * 0.2)
            time.sleep(delay + jitter)

    assert last_error is not None
    raise last_error
