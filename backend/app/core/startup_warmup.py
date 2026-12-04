"""Process-local startup warmup coordination for heavyweight ML models."""

from __future__ import annotations

import threading

import structlog

logger = structlog.get_logger(__name__)

_warmup_started = threading.Event()
_warmup_finished = threading.Event()


def mark_model_warmup_started() -> None:
    """Mark startup model warmup as started in this process."""
    _warmup_started.set()


def mark_model_warmup_complete() -> None:
    """Mark startup model warmup as complete in this process."""
    _warmup_finished.set()


def mark_model_warmup_failed(*, error: str) -> None:
    """Mark startup model warmup as failed and unblock waiters."""
    logger.warning("startup_model_warmup_failed", error=error)
    _warmup_finished.set()


def wait_for_model_warmup(timeout_seconds: int) -> bool:
    """Wait for startup model warmup completion.

    Returns ``True`` when warmup completed (successfully or not),
    ``False`` on timeout.
    """
    if not _warmup_started.is_set():
        return True
    return _warmup_finished.wait(timeout=timeout_seconds)

