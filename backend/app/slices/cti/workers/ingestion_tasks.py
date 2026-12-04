"""Dramatiq actors for Stage-1 ingestion dispatching."""

from __future__ import annotations

from typing import Literal

import dramatiq
import structlog

from app.core.db.session import SessionLocal
from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401
from app.slices.cti.repositories import SourceRepository
from app.slices.cti.services.fetch import SourceHealthService, SourceSchedulerService
from app.slices.cti.workers.fetch_tasks import run_cti_source_fetch
from app.slices.cti.workers.queues import INGESTION_QUEUE

logger = structlog.get_logger(__name__)


@dramatiq.actor(queue_name=INGESTION_QUEUE, max_retries=2, min_backoff=30_000, max_backoff=300_000, time_limit=900_000)
def run_cti_due_sources(source_scope: Literal["all", "rss", "kev", "epss"] = "all") -> None:
    db = SessionLocal()
    try:
        source_repository = SourceRepository(db)
        health_service = SourceHealthService()
        scheduler_service = SourceSchedulerService(health_service)
        due_sources = source_repository.list_due_sources(scope=source_scope)
        eligible_sources = scheduler_service.select_eligible_sources(due_sources)
        enqueue_failures = 0
        for source in eligible_sources:
            try:
                run_cti_source_fetch.send(str(source.id))
            except Exception as exc:  # noqa: BLE001
                enqueue_failures += 1
                logger.exception(
                    "cti_stage1_due_source_enqueue_failed",
                    source_scope=source_scope,
                    source_id=str(source.id),
                    error=str(exc),
                )
        logger.info(
            "cti_stage1_due_sources_enqueued",
            source_scope=source_scope,
            due=len(due_sources),
            eligible=len(eligible_sources),
            enqueue_failures=enqueue_failures,
        )
    finally:
        db.close()
