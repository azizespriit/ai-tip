"""Dependency wiring for CTI Stage-1 APIs and workers."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.db.session import SessionLocal
from app.slices.cti.clients import EpssClient, HttpArticleClient, KevClient, RssClient
from app.slices.cti.repositories import ArticleRepository, IngestionJobEventRepository, IngestionJobRepository, RawArtifactRepository, SourceRepository
from app.slices.cti.services.fetch import (
    ApiFetchService,
    ArticlePageFetchService,
    ContentClassifierService,
    FeedFetchService,
    FetchDecisionService,
    FetchFingerprintService,
    SourceHealthService,
    SourceSchedulerService,
)
from app.slices.cti.services.orchestration import ArticlePipelineService, IngestionOrchestrator
from app.slices.cti.services.query import (
    ArticleDetailService,
    ArticleQueryService,
    IngestionJobQueryService,
    SourceManagementService,
)
from app.slices.cti.services.shared import (
    CircuitBreakerService,
    DeduplicationService,
    IdempotencyService,
    Stage1MetricsService,
)


def get_db_session() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_source_repository(db: Session = Depends(get_db_session)) -> SourceRepository:
    return SourceRepository(db)


def get_article_repository(db: Session = Depends(get_db_session)) -> ArticleRepository:
    return ArticleRepository(db)


def get_ingestion_job_repository(db: Session = Depends(get_db_session)) -> IngestionJobRepository:
    return IngestionJobRepository(db)


def get_raw_artifact_repository(db: Session = Depends(get_db_session)) -> RawArtifactRepository:
    return RawArtifactRepository(db)


def get_source_management_service(
    repository: SourceRepository = Depends(get_source_repository),
) -> SourceManagementService:
    return SourceManagementService(repository)


def get_article_query_service(
    db: Session = Depends(get_db_session),
) -> ArticleQueryService:
    return ArticleQueryService(db)


def get_article_detail_service(
    db: Session = Depends(get_db_session),
) -> ArticleDetailService:
    return ArticleDetailService(db)


def get_ingestion_job_query_service(
    repository: IngestionJobRepository = Depends(get_ingestion_job_repository),
) -> IngestionJobQueryService:
    return IngestionJobQueryService(repository)


def get_ingestion_orchestrator(
    source_repository: SourceRepository = Depends(get_source_repository),
    ingestion_job_repository: IngestionJobRepository = Depends(get_ingestion_job_repository),
    article_repository: ArticleRepository = Depends(get_article_repository),
    raw_artifact_repository: RawArtifactRepository = Depends(get_raw_artifact_repository),
    db: Session = Depends(get_db_session),
) -> IngestionOrchestrator:
    rss_client = RssClient()
    http_client = HttpArticleClient()
    kev_client = KevClient()
    epss_client = EpssClient()

    page_fetch_service = ArticlePageFetchService(http_client)
    fingerprint_service = FetchFingerprintService()
    feed_fetch_service = FeedFetchService(rss_client, page_fetch_service, fingerprint_service)
    api_fetch_service = ApiFetchService(kev_client, epss_client)
    source_health_service = SourceHealthService()
    source_scheduler_service = SourceSchedulerService(source_health_service)
    idempotency_service = IdempotencyService(article_repository, raw_artifact_repository)
    dedup_service = DeduplicationService(idempotency_service)
    circuit_breaker_service = CircuitBreakerService(source_health_service)
    metrics_service = Stage1MetricsService()
    article_pipeline_service = ArticlePipelineService()
    job_event_repository = IngestionJobEventRepository(db)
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
