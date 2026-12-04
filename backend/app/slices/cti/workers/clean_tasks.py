"""Stage-2 clean actor and Stage2->Stage3 handoff."""

from __future__ import annotations

from contextlib import contextmanager
from uuid import UUID

import dramatiq
import structlog

from app.core.db.session import SessionLocal
from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401
from app.slices.cti.repositories import (
    ArticleRepository,
    IngestionJobEventRepository,
    IngestionJobRepository,
    RawArtifactRepository,
)
from app.slices.cti.services.clean.boilerplate_detection_service import BoilerplateDetectionService
from app.slices.cti.services.clean.canonical_text_service import CanonicalTextService
from app.slices.cti.services.clean.clean_decision_service import CleanDecisionService
from app.slices.cti.services.clean.content_hash_service import ContentHashService
from app.slices.cti.services.clean.extractor_orchestrator_service import ExtractorOrchestratorService
from app.slices.cti.services.clean.language_detection_service import LanguageDetectionService
from app.slices.cti.services.clean.quality_scoring_service import QualityScoringService
from app.slices.cti.services.clean.source_specific_cleaning_service import SourceSpecificCleaningService
from app.slices.cti.services.clean.stage2_clean_orchestrator import Stage2CleanOrchestrator
from app.slices.cti.services.clean.text_normalization_service import TextNormalizationService
from app.slices.cti.services.clean.truncation_detection_service import TruncationDetectionService
from app.slices.cti.services.fetch.content_classifier_service import ContentClassifierService
from app.slices.cti.services.orchestration import ArticlePipelineService
from app.slices.cti.workers.queues import PROCESSING_QUEUE

logger = structlog.get_logger(__name__)


@contextmanager
def _db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _build_orchestrator(db) -> Stage2CleanOrchestrator:
    truncation = TruncationDetectionService()
    boilerplate = BoilerplateDetectionService()

    return Stage2CleanOrchestrator(
        article_repository=ArticleRepository(db),
        raw_artifact_repository=RawArtifactRepository(db),
        ingestion_job_repository=IngestionJobRepository(db),
        job_event_repository=IngestionJobEventRepository(db),
        content_classifier=ContentClassifierService(),
        extractor=ExtractorOrchestratorService(),
        normalization_service=TextNormalizationService(),
        source_specific_cleaning=SourceSpecificCleaningService(),
        language_detection=LanguageDetectionService(),
        quality_scoring=QualityScoringService(truncation, boilerplate),
        clean_decision=CleanDecisionService(),
        content_hash_service=ContentHashService(),
        canonical_text_service=CanonicalTextService(),
        article_pipeline_service=ArticlePipelineService(),
    )


@dramatiq.actor(queue_name=PROCESSING_QUEUE, max_retries=2, min_backoff=30_000, max_backoff=300_000, time_limit=900_000)
def stage2_clean_article(
    *,
    article_id: str,
    artifact_id: str,
    source_id: str,
    canonical_url: str,
    fetched_at: str,
) -> None:
    with _db_session() as db:
        orchestrator = _build_orchestrator(db)
        result = orchestrator.run(
            article_id=UUID(article_id),
            artifact_id=UUID(artifact_id),
            source_id=UUID(source_id),
        )
        logger.info(
            "cti_stage2_clean_completed",
            article_id=article_id,
            artifact_id=artifact_id,
            source_id=source_id,
            canonical_url=canonical_url,
            fetched_at=fetched_at,
            status=result.status,
            usability_decision=result.usability_decision,
            extraction_method=result.extraction_method,
        )
