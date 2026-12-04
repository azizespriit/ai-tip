"""Structured stage timing for chatbot pipeline."""

from __future__ import annotations

from contextlib import contextmanager
from time import perf_counter
from typing import Iterator

import structlog

logger = structlog.get_logger(__name__)


@contextmanager
def stage_span(stage: str, **meta) -> Iterator[None]:
    started = perf_counter()
    logger.info("chatbot_stage_started", stage=stage, **meta)
    try:
        yield
    except Exception as exc:  # noqa: BLE001
        elapsed_ms = int((perf_counter() - started) * 1000)
        logger.exception(
            "chatbot_stage_failed",
            stage=stage,
            elapsed_ms=elapsed_ms,
            error=str(exc),
            **meta,
        )
        raise
    elapsed_ms = int((perf_counter() - started) * 1000)
    logger.info("chatbot_stage_completed", stage=stage, elapsed_ms=elapsed_ms, **meta)
