"""Dramatiq actors for Stage-1 source fetch execution."""

from __future__ import annotations

from contextlib import contextmanager
from uuid import UUID

import dramatiq
import structlog

from app.core.db.session import SessionLocal
from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401
from app.slices.cti.clients import EpssClient, HttpArticleClient, KevClient, RssClient
from app.slices.cti.repositories import (
    ArticleRepository,
    IngestionJobEventRepository,
    IngestionJobRepository,
    RawArtifactRepository,
    SourceRepository,
)
from app.slices.cti.services.fetch import (
    ApiFetchService,
    ArticlePageFetchService,
    FeedFetchService,
    SourceHealthService,
    SourceSchedulerService,
)
from app.slices.cti.services.fetch.content_classifier_service import ContentClassifierService
from app.slices.cti.services.fetch.fetch_decision_service import FetchDecisionService
from app.slices.cti.services.fetch.fetch_fingerprint_service import FetchFingerprintService
from app.slices.cti.services.orchestration import ArticlePipelineService, IngestionOrchestrator
from app.slices.cti.services.orchestration.retry_policy_service import TerminalFetchError
from app.slices.cti.services.shared import (
    CircuitBreakerService,
    DeduplicationService,
    IdempotencyService,
    Stage1MetricsService,
)
from app.slices.cti.workers.queues import INGESTION_QUEUE

logger = structlog.get_logger(__name__)


@contextmanager
def _db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _build_orchestrator(db) -> IngestionOrchestrator:
    source_repository = SourceRepository(db)
    ingestion_job_repository = IngestionJobRepository(db)
    article_repository = ArticleRepository(db)
    raw_artifact_repository = RawArtifactRepository(db)
    job_event_repository = IngestionJobEventRepository(db)

    rss_client = RssClient()
    http_client = HttpArticleClient()
    kev_client = KevClient()
    epss_client = EpssClient()

    fingerprint_service = FetchFingerprintService()
    page_fetch_service = ArticlePageFetchService(http_client)
    feed_fetch_service = FeedFetchService(rss_client, page_fetch_service, fingerprint_service)
    api_fetch_service = ApiFetchService(kev_client, epss_client)
    source_health_service = SourceHealthService()
    source_scheduler_service = SourceSchedulerService(source_health_service)
    idempotency_service = IdempotencyService(article_repository, raw_artifact_repository)
    dedup_service = DeduplicationService(idempotency_service)
    circuit_breaker_service = CircuitBreakerService(source_health_service)
    metrics_service = Stage1MetricsService()
    article_pipeline_service = ArticlePipelineService()
    fetch_decision_service = FetchDecisionService()
    content_classifier_service = ContentClassifierService()

    return IngestionOrchestrator(
        source_repository=source_repository,
        ingestion_job_repository=ingestion_job_repository,
        article_repository=article_repository,
        raw_artifact_repository=raw_artifact_repository,
        job_event_repository=job_event_repository,
        feed_fetch_service=feed_fetch_service,
        api_fetch_service=api_fetch_service,
        source_scheduler_service=source_scheduler_service,
        idempotency_service=idempotency_service,
        deduplication_service=dedup_service,
        circuit_breaker_service=circuit_breaker_service,
        metrics_service=metrics_service,
        article_pipeline_service=article_pipeline_service,
        fetch_decision_service=fetch_decision_service,
        content_classifier_service=content_classifier_service,
    )


@dramatiq.actor(queue_name=INGESTION_QUEUE, max_retries=2, min_backoff=30_000, max_backoff=300_000, time_limit=900_000)
def run_cti_source_fetch(source_id: str) -> None:
    with _db_session() as db:
        orchestrator = _build_orchestrator(db)
        try:
            summary = orchestrator.run_source_by_id(UUID(source_id))
            logger.info(
                "cti_stage1_source_actor_completed",
                source_id=source_id,
                job_id=str(summary.job_id),
                status=summary.status,
                fetched=summary.fetched,
                processed=summary.processed,
                failed=summary.failed,
            )
        except TerminalFetchError as exc:
            logger.warning(
                "cti_stage1_source_actor_skipped",
                source_id=source_id,
                reason=str(exc),
            )
