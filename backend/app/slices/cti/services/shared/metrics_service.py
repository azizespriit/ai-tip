"""Structured Stage-1 metrics logging helpers."""

from __future__ import annotations

import structlog

logger = structlog.get_logger(__name__)


class Stage1MetricsService:
    def source_start(self, *, source_id: str, job_id: str) -> None:
        logger.info("cti_stage1_source_start", source_id=source_id, job_id=job_id)

    def source_complete(
        self,
        *,
        source_id: str,
        job_id: str,
        fetched: int,
        processed: int,
        failed: int,
    ) -> None:
        logger.info(
            "cti_stage1_source_complete",
            source_id=source_id,
            job_id=job_id,
            fetched=fetched,
            processed=processed,
            failed=failed,
        )

    def item_event(
        self,
        *,
        source_id: str,
        job_id: str,
        artifact_id: str | None,
        canonical_url: str | None,
        http_status: int | None,
        fetch_status: str,
        failure_class: str | None = None,
    ) -> None:
        logger.info(
            "cti_stage1_item_event",
            source_id=source_id,
            job_id=job_id,
            artifact_id=artifact_id,
            canonical_url=canonical_url,
            http_status=http_status,
            fetch_status=fetch_status,
            failure_class=failure_class,
        )
