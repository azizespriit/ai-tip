"""Stage-5 embed actors."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
from uuid import UUID, uuid4

import dramatiq
import structlog

from app.core.config import settings
from app.core.db.session import SessionLocal
from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401
from app.slices.cti.clients import CtiQdrantClient, EmbeddingClient
from app.slices.cti.repositories import (
    ArticleRepository,
    ArticleTagRepository,
    IngestionJobRepository,
    IocRepository,
    SourceRepository,
)
from app.slices.cti.repositories.ingestion_job_event_repository import (
    IngestionJobEventRepository,
)
from app.slices.cti.services.embed.eligibility_service import Stage5EligibilityService
from app.slices.cti.services.embed.embedding_retry_service import EmbeddingRetryService
from app.slices.cti.services.embed.embedding_service import EmbeddingService
from app.slices.cti.services.embed.embedding_text_builder_service import EmbeddingTextBuilderService
from app.slices.cti.services.embed.qdrant_payload_builder_service import QdrantPayloadBuilderService
from app.slices.cti.services.embed.qdrant_upsert_service import QdrantUpsertService
from app.slices.cti.services.embed.stage5_embed_pipeline_service import (
    Stage5EmbedPipelineService,
    Stage5EmbedRequest,
)
from app.slices.cti.services.embed.stage5_persistence_service import Stage5PersistenceService
from app.slices.cti.services.embed.qdrant_collection_service import QdrantCollectionService
from app.slices.cti.workers.queues import EMBEDDING_QUEUE

logger = structlog.get_logger(__name__)


@contextmanager
def _db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _build_pipeline(db) -> Stage5EmbedPipelineService:
    article_repo = ArticleRepository(db)
    embedding_client = EmbeddingClient()
    qdrant_client = CtiQdrantClient()

    # Ensure Qdrant collection exists before attempting any upserts
    collection_service = QdrantCollectionService(
        qdrant_client=qdrant_client,
        collection_name=settings.cti_stage5_qdrant_collection,
        expected_dimension=settings.cti_stage5_expected_vector_dimension,
        auto_create=settings.cti_stage5_auto_create_collection,
    )
    collection_service.ensure_ready()

    return Stage5EmbedPipelineService(
        article_repository=article_repo,
        source_repository=SourceRepository(db),
        article_tag_repository=ArticleTagRepository(db),
        ioc_repository=IocRepository(db),
        ingestion_job_repository=IngestionJobRepository(db),
        event_repository=IngestionJobEventRepository(db),
        eligibility_service=Stage5EligibilityService(
            text_version=settings.cti_stage5_embedding_text_version,
        ),
        text_builder_service=EmbeddingTextBuilderService(),
        embedding_service=EmbeddingService(embedding_client=embedding_client),
        payload_builder_service=QdrantPayloadBuilderService(),
        qdrant_upsert_service=QdrantUpsertService(
            qdrant_client=qdrant_client,
            collection_name=settings.cti_stage5_qdrant_collection,
        ),
        persistence_service=Stage5PersistenceService(article_repository=article_repo),
        retry_service=EmbeddingRetryService(
            max_attempts=settings.cti_stage5_retry_max_attempts,
            base_seconds=settings.cti_stage5_retry_base_seconds,
            max_seconds=settings.cti_stage5_retry_max_seconds,
        ),
    )


@dramatiq.actor(queue_name=EMBEDDING_QUEUE, max_retries=2, min_backoff=30_000, max_backoff=300_000, time_limit=900_000)
def stage5_embed_article(
    *,
    article_id: str,
    source_id: str,
    canonical_url: str,
    content_hash: str | None,
    language: str | None,
    word_count: int | None,
    paragraph_count: int | None,
    enrich_job_id: str,
    processed_at: str,
    enrichment_status: str,
    cves: list[dict],
    correlation_summary: dict,
    iocs: list[dict],
    entities: list[dict],
    tags: list[dict],
    attack_techniques: list[dict],
    extract_job_id: str | None,
    cleaner_provenance: dict,
) -> None:
    with _db_session() as db:
        pipeline = _build_pipeline(db)
        result = pipeline.run(
            Stage5EmbedRequest(
                article_id=UUID(article_id),
                source_id=UUID(source_id),
                canonical_url=canonical_url,
                content_hash=content_hash,
                language=language,
                word_count=word_count,
                paragraph_count=paragraph_count,
                enrich_job_id=UUID(enrich_job_id),
                processed_at=processed_at,
                enrichment_status=enrichment_status,
                cves=cves or [],
                correlation_summary=correlation_summary or {},
                iocs=iocs or [],
                entities=entities or [],
                tags=tags or [],
                attack_techniques=attack_techniques or [],
                extract_job_id=extract_job_id,
                cleaner_provenance=cleaner_provenance or {},
                force_reembed=False,
            )
        )
        if result.status == "embedded":
            try:
                from app.slices.scoring.workers import score_article_for_profiled_users

                score_article_for_profiled_users.send(article_id=article_id, trigger="cti_stage5_embed")
            except Exception:  # noqa: BLE001
                logger.exception("cti_stage5_scoring_dispatch_failed", article_id=article_id)
        logger.info(
            "cti_stage5_embed_completed",
            article_id=article_id,
            source_id=source_id,
            canonical_url=canonical_url,
            enrich_job_id=enrich_job_id,
            job_id=str(result.job_id),
            status=result.status,
            decision=result.decision.value,
            embedded=result.embedded,
            qdrant_point_id=result.qdrant_point_id,
            skip_reason=result.skip_reason,
        )


@dramatiq.actor(queue_name=EMBEDDING_QUEUE, max_retries=2, min_backoff=30_000, max_backoff=300_000, time_limit=900_000)
def stage5_reembed_article(*, article_id: str) -> None:
    with _db_session() as db:
        article_repository = ArticleRepository(db)
        article = article_repository.get_article_by_id(UUID(article_id))
        if article is None:
            raise ValueError("stage5:reembed_article_not_found")

        pipeline = _build_pipeline(db)
        result = pipeline.run(
            Stage5EmbedRequest(
                article_id=article.id,
                source_id=article.source_id,
                canonical_url=article.canonical_url,
                content_hash=article.content_hash,
                language=article.language,
                word_count=article.word_count,
                paragraph_count=article.paragraph_count,
                enrich_job_id=uuid4(),
                processed_at=datetime.now(UTC).isoformat(),
                enrichment_status="full",
                cves=[],
                correlation_summary={},
                iocs=[],
                entities=[],
                tags=[],
                attack_techniques=[],
                extract_job_id=None,
                cleaner_provenance=article.cleaner_provenance or {},
                force_reembed=True,
            )
        )
        if result.status == "embedded":
            try:
                from app.slices.scoring.workers import score_article_for_profiled_users

                score_article_for_profiled_users.send(article_id=article_id, trigger="cti_stage5_reembed")
            except Exception:  # noqa: BLE001
                logger.exception("cti_stage5_reembed_scoring_dispatch_failed", article_id=article_id)
        logger.info(
            "cti_stage5_reembed_completed",
            article_id=article_id,
            job_id=str(result.job_id),
            status=result.status,
            decision=result.decision.value,
            embedded=result.embedded,
            qdrant_point_id=result.qdrant_point_id,
        )
