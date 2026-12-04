"""Stage-5 embed/index pipeline orchestration.

Integrates eligibility gating, CTI-signal-rich text construction,
embedding generation, rich Qdrant upsert, provenance persistence,
and a typed job event trail.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

import structlog

from app.slices.cti.dto.embed_dto import (
    Stage5IndexingMetadata,
    Stage5ProcessResult,
)
from app.slices.cti.enums import Stage5Decision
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
from app.slices.cti.services.embed.embedding_retry_service import (
    EmbeddingRetryService,
    RetryableEmbeddingError,
    TerminalEmbeddingError,
)
from app.slices.cti.services.embed.embedding_service import EmbeddingService
from app.slices.cti.services.embed.embedding_text_builder_service import EmbeddingTextBuilderService
from app.slices.cti.services.embed.qdrant_payload_builder_service import QdrantPayloadBuilderService
from app.slices.cti.services.embed.qdrant_upsert_service import QdrantUpsertService
from app.slices.cti.services.embed.stage5_persistence_service import Stage5PersistenceService

logger = structlog.get_logger(__name__)

STAGE = "stage5"


@dataclass(slots=True)
class Stage5EmbedRequest:
    article_id: UUID
    source_id: UUID
    canonical_url: str
    content_hash: str | None
    language: str | None
    word_count: int | None
    paragraph_count: int | None
    enrich_job_id: UUID
    processed_at: str
    enrichment_status: str
    cves: list[dict]
    correlation_summary: dict
    iocs: list[dict]
    entities: list[dict]
    tags: list[dict]
    attack_techniques: list[dict]
    extract_job_id: str | None
    cleaner_provenance: dict
    force_reembed: bool = False


@dataclass(slots=True)
class Stage5RunResult:
    article_id: UUID
    source_id: UUID
    job_id: UUID
    status: str
    decision: Stage5Decision
    qdrant_point_id: str | None
    embedded: bool
    skip_reason: str | None


class Stage5EmbedPipelineService:
    def __init__(
        self,
        *,
        article_repository: ArticleRepository,
        source_repository: SourceRepository,
        article_tag_repository: ArticleTagRepository,
        ioc_repository: IocRepository,
        ingestion_job_repository: IngestionJobRepository,
        event_repository: IngestionJobEventRepository,
        eligibility_service: Stage5EligibilityService,
        text_builder_service: EmbeddingTextBuilderService,
        embedding_service: EmbeddingService,
        payload_builder_service: QdrantPayloadBuilderService,
        qdrant_upsert_service: QdrantUpsertService,
        persistence_service: Stage5PersistenceService,
        retry_service: EmbeddingRetryService,
    ) -> None:
        self._articles = article_repository
        self._sources = source_repository
        self._tags = article_tag_repository
        self._iocs = ioc_repository
        self._jobs = ingestion_job_repository
        self._events = event_repository
        self._eligibility = eligibility_service
        self._text_builder = text_builder_service
        self._embedding = embedding_service
        self._payload_builder = payload_builder_service
        self._upsert = qdrant_upsert_service
        self._persistence = persistence_service
        self._retry = retry_service

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def run(self, request: Stage5EmbedRequest) -> Stage5RunResult:
        job = self._jobs.create_embed_job(source_id=request.source_id)
        self._jobs.increment_fetched(job)

        article = self._articles.get_article_by_id(request.article_id)
        if article is None:
            self._jobs.increment_failed(job)
            self._jobs.fail_job(job, error_message="stage5:article_not_found")
            raise ValueError("stage5:article_not_found")

        try:
            result = self._process(article=article, request=request, job_id=job.id)
            self._jobs.increment_processed(job)
            self._jobs.complete_job(job)
            return Stage5RunResult(
                article_id=article.id,
                source_id=article.source_id,
                job_id=job.id,
                status=article.status,
                decision=result.decision,
                qdrant_point_id=result.qdrant_point_id,
                embedded=result.decision in {Stage5Decision.EMBEDDED, Stage5Decision.REINDEX},
                skip_reason=result.skip_reason,
            )
        except Exception as exc:  # noqa: BLE001
            self._jobs.increment_failed(job)
            self._jobs.fail_job(job, error_message=str(exc))
            logger.exception(
                "cti_stage5_embed_failed",
                article_id=str(request.article_id),
                job_id=str(job.id),
                error=str(exc),
            )
            try:
                self._articles.mark_embed_deferred(
                    article,
                    error_message=f"stage5:failed:{type(exc).__name__}",
                    commit=True,
                )
            except Exception:  # noqa: BLE001
                logger.exception("cti_stage5_mark_deferred_error", article_id=str(request.article_id))
            raise

    # ------------------------------------------------------------------
    # Internal pipeline
    # ------------------------------------------------------------------

    def _process(self, *, article, request: Stage5EmbedRequest, job_id: UUID) -> Stage5ProcessResult:
        # 1. Build embedding text (needed for hash before eligibility check)
        text_result = self._text_builder.build(
            title=article.title,
            summary=getattr(article, "canonical_summary", None),
            cleaned_content=article.cleaned_content,
            analysis_text=getattr(article, "canonical_analysis_text", None),
            tags=request.tags,
            cves=request.cves,
            attack_techniques=request.attack_techniques,
            entities=request.entities,
        )

        # 2. Eligibility check
        decision = self._eligibility.evaluate(
            article=article,
            embedding_text_hash=text_result.text_hash,
            enrichment_status=request.enrichment_status,
            force_reembed=request.force_reembed,
        )

        if decision in {Stage5Decision.SKIPPED_NOT_ELIGIBLE, Stage5Decision.SKIPPED_ALREADY_INDEXED}:
            self._events.create_event(
                job_id=job_id,
                article_id=article.id,
                event_kind="ITEM_EMBED_SKIPPED",
                stage=STAGE,
                decision=decision.value,
                reason=decision.value,
            )
            return Stage5ProcessResult(
                decision=decision,
                article_id=str(article.id),
                skip_reason=decision.value,
            )

        if decision == Stage5Decision.FAILED_TERMINAL:
            self._events.create_event(
                job_id=job_id,
                article_id=article.id,
                event_kind="ITEM_EMBED_FAILED",
                stage=STAGE,
                decision=decision.value,
                reason="terminal_precondition_failure",
            )
            raise TerminalEmbeddingError(f"stage5:terminal:{decision.value}")

        # 3. Resolve source for payload
        source = self._sources.get_source_by_id(article.source_id)
        if source is None:
            raise TerminalEmbeddingError("stage5:source_not_found")

        # 4. Resolve tags/IOCs from DB if not in dispatch payload
        tags = request.tags or [
            {"label": row.label, "score": row.score}
            for row in self._tags.list_for_article(article_id=article.id)
        ]
        iocs = request.iocs or [
            {"ioc_type": row.ioc_type, "value": row.value}
            for row in self._iocs.list_for_article(article_id=article.id)
        ]

        model_name = self._embedding.model_name

        # 5. Build Qdrant payload
        payload = self._payload_builder.build(
            article=article,
            source_name=source.name,
            source_type=getattr(source, "source_type", None),
            enrichment_status=request.enrichment_status,
            tags=tags,
            iocs=iocs,
            entities=request.entities or [],
            attack_techniques=request.attack_techniques or [],
            cves=request.cves or [],
            embedding_model=model_name,
            embedding_text_version=text_result.text_version,
        )

        # 6. Embed + upsert (with retry)
        vector = self._retry.run(lambda: self._embedding.encode(text=text_result.text))
        point_id = self._retry.run(
            lambda: self._upsert.upsert(
                article_id=str(article.id),
                vector=vector,
                payload=payload,
            )
        )

        # 7. Persist provenance
        metadata = Stage5IndexingMetadata(
            article_id=str(article.id),
            qdrant_point_id=point_id,
            embedding_model=model_name,
            embedding_text_hash=text_result.text_hash,
            embedding_text_version=text_result.text_version,
            vector_dimension=len(vector),
        )
        self._persistence.persist_indexing_metadata(
            article=article,
            metadata=metadata,
            commit=True,
        )

        # 8. Event trail
        self._events.create_event(
            job_id=job_id,
            article_id=article.id,
            event_kind="ITEM_EMBEDDED",
            stage=STAGE,
            decision=decision.value,
            metadata={
                "qdrant_point_id": point_id,
                "embedding_model": model_name,
                "embedding_text_hash": text_result.text_hash,
                "vector_dimension": len(vector),
                "char_count": text_result.char_count,
                "sections": text_result.sections_included,
            },
        )

        return Stage5ProcessResult(
            decision=decision,
            article_id=str(article.id),
            qdrant_point_id=point_id,
            embedding_model=model_name,
            embedding_text_hash=text_result.text_hash,
            vector_dimension=len(vector),
        )
