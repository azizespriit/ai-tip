"""Reprocess raw SecurityWeek articles through the fixed Stage 2 pipeline."""
import asyncio
from uuid import UUID
from app.core.db.session import AsyncSessionLocal
from sqlalchemy import text

SOURCE_ID = "468ee550-2c1a-4f33-9ee2-e73ab96237ab"


async def reprocess():
    async with AsyncSessionLocal() as db:
        # Get raw articles + their artifacts
        r = await db.execute(text("""
            SELECT a.id as article_id, a.title,
                   ra.id as artifact_id
            FROM cti_articles a
            JOIN cti_raw_artifacts ra ON ra.article_id = a.id
            WHERE a.source_id = :sid AND a.status = 'raw'
            ORDER BY a.created_at
        """), {"sid": SOURCE_ID})
        pairs = r.fetchall()
        print(f"Found {len(pairs)} raw articles to reprocess\n")

    # Import and run Stage 2 synchronously for each
    from app.core.db.session import SessionLocal
    from app.slices.cti.services.clean.stage2_clean_orchestrator import Stage2CleanOrchestrator
    from app.slices.cti.services.clean.quality_scoring_service import QualityScoringService
    from app.slices.cti.services.clean.clean_decision_service import CleanDecisionService
    from app.slices.cti.services.clean.extractor_orchestrator_service import ExtractorOrchestratorService
    from app.slices.cti.services.clean.text_normalization_service import TextNormalizationService
    from app.slices.cti.services.clean.source_specific_cleaning_service import SourceSpecificCleaningService
    from app.slices.cti.services.clean.language_detection_service import LanguageDetectionService
    from app.slices.cti.services.clean.content_hash_service import ContentHashService
    from app.slices.cti.services.clean.canonical_text_service import CanonicalTextService
    from app.slices.cti.services.clean.truncation_detection_service import TruncationDetectionService
    from app.slices.cti.services.clean.boilerplate_detection_service import BoilerplateDetectionService
    from app.slices.cti.services.fetch.content_classifier_service import ContentClassifierService
    from app.slices.cti.services.orchestration.article_pipeline_service import ArticlePipelineService
    from app.slices.cti.repositories import (
        ArticleRepository,
        IngestionJobEventRepository,
        IngestionJobRepository,
        RawArtifactRepository,
    )

    db = SessionLocal()
    try:
        orchestrator = Stage2CleanOrchestrator(
            article_repository=ArticleRepository(db),
            raw_artifact_repository=RawArtifactRepository(db),
            ingestion_job_repository=IngestionJobRepository(db),
            job_event_repository=IngestionJobEventRepository(db),
            content_classifier=ContentClassifierService(),
            extractor=ExtractorOrchestratorService(),
            normalization_service=TextNormalizationService(),
            source_specific_cleaning=SourceSpecificCleaningService(),
            language_detection=LanguageDetectionService(),
            quality_scoring=QualityScoringService(
                truncation_service=TruncationDetectionService(),
                boilerplate_service=BoilerplateDetectionService(),
            ),
            clean_decision=CleanDecisionService(),
            content_hash_service=ContentHashService(),
            canonical_text_service=CanonicalTextService(),
            article_pipeline_service=ArticlePipelineService(),
        )

        for row in pairs:
            article_id = row.article_id
            artifact_id = row.artifact_id
            title = row.title
            try:
                result = orchestrator.run(
                    article_id=article_id,
                    artifact_id=artifact_id,
                    source_id=UUID(SOURCE_ID),
                )
                print(f"OK  {title} => status={result.status}, usability={result.usability_decision}")
            except Exception as exc:
                print(f"ERR {title} => {exc}")
    finally:
        db.close()


asyncio.run(reprocess())
