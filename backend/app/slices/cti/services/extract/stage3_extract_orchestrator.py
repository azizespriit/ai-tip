"""Stage-3 extraction orchestrator — gate → extract → persist → dispatch."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

import structlog

from app.slices.cti.dto.extract_dto import (
    AttackMappingRecord,
    ClassificationRecord,
    EntityRecord,
    IocRecord,
    Stage3ExtractResult,
    Stage4DispatchPayload,
)
from app.slices.cti.enums import JobEventKind, Stage3Decision
from app.slices.cti.repositories import (
    ArticleRepository,
    ArticleTagRepository,
    EntityRepository,
    IngestionJobEventRepository,
    IngestionJobRepository,
)
from app.slices.cti.services.extract.attack import AttackMappingService
from app.slices.cti.services.extract.classification import ArticleClassificationService
from app.slices.cti.services.extract.entity import ThreatEntityExtractionService
from app.slices.cti.services.extract.ioc import IocDecisionService
from app.slices.cti.services.extract.stage3_persistence_service import Stage3PersistenceService
from app.slices.cti.services.orchestration import ArticlePipelineService

logger = structlog.get_logger(__name__)

TERMINAL_STATUSES: frozenset[str] = frozenset({"extracted", "enriched", "embedded"})


@dataclass(slots=True)
class Stage3ExtractRequest:
    """Inbound message from Stage 2."""

    article_id: UUID
    source_id: UUID
    artifact_id: UUID
    canonical_url: str
    content_hash: str
    language: str
    word_count: int
    paragraph_count: int
    is_probably_truncated: bool
    usability_decision: str
    cleaned_content: str
    content_kind: str
    cleaner_provenance: dict
    force_reprocess: bool = False


@dataclass(slots=True)
class Stage3RunResult:
    """Worker-facing summary of a Stage-3 run."""

    article_id: UUID
    source_id: UUID
    job_id: UUID
    decision: Stage3Decision
    ioc_count: int
    entity_count: int
    tag_count: int
    attack_count: int
    dispatched_to_stage4: bool
    skip_reason: str | None


class Stage3ExtractOrchestrator:
    """Single entry-point for Stage-3 extraction.

    Lifecycle:
    1. Create extract job & gate checks (terminal / usability).
    2. Run extraction sub-pipelines (IOC → Entity → Classification → ATT&CK).
    3. Persist all results in a single transaction.
    4. Dispatch to Stage 4 if the article was not already terminal.
    5. Record job events throughout for observability.
    """

    def __init__(
        self,
        *,
        article_repository: ArticleRepository,
        ingestion_job_repository: IngestionJobRepository,
        ingestion_job_event_repository: IngestionJobEventRepository,
        persistence_service: Stage3PersistenceService,
        ioc_decision_service: IocDecisionService,
        entity_extraction_service: ThreatEntityExtractionService,
        article_classification_service: ArticleClassificationService,
        attack_mapping_service: AttackMappingService,
        article_pipeline_service: ArticlePipelineService,
    ) -> None:
        self._articles = article_repository
        self._jobs = ingestion_job_repository
        self._events = ingestion_job_event_repository
        self._persistence = persistence_service
        self._ioc = ioc_decision_service
        self._entity = entity_extraction_service
        self._classification = article_classification_service
        self._attack = attack_mapping_service
        self._dispatch = article_pipeline_service

    # ------------------------------------------------------------------
    # Public entry-point
    # ------------------------------------------------------------------

    def run(self, request: Stage3ExtractRequest) -> Stage3RunResult:
        job = self._jobs.create_extract_job(source_id=request.source_id)
        self._jobs.increment_fetched(job)

        article = self._articles.get_article_by_id(request.article_id)
        if article is None:
            self._fail_job(job, error="stage3:article_not_found")
            raise ValueError(f"stage3:article_not_found:{request.article_id}")

        try:
            result = self._process(article=article, request=request, job_id=job.id)

            # Record event
            event_kind = (
                JobEventKind.ITEM_EXTRACTED
                if result.decision == Stage3Decision.EXTRACTED
                else JobEventKind.ITEM_EXTRACT_SKIPPED
            )
            self._events.create_event(
                job_id=job.id,
                event_kind=event_kind.value,
                stage="extract",
                article_id=request.article_id,
                decision=result.decision.value,
                reason=result.skip_reason,
                metadata={
                    "ioc_count": len(result.iocs),
                    "entity_count": len(result.entities),
                    "classification_count": len(result.classifications),
                    "attack_count": len(result.attack_mappings),
                },
            )

            self._jobs.increment_processed(job)
            self._jobs.complete_job(job)

            # Persist
            is_terminal = article.status in TERMINAL_STATUSES
            counts = {"ioc_count": 0, "entity_count": 0, "tag_count": 0, "attack_count": 0}
            dispatched = False

            if result.decision == Stage3Decision.EXTRACTED:
                counts = self._persistence.persist(
                    result,
                    mark_extracted=not is_terminal,
                )
                if not is_terminal:
                    payload = self._build_dispatch_payload(article, result)
                    self._dispatch.dispatch_stage4_enrich(
                        article_id=str(payload.article_id),
                        source_id=str(payload.source_id),
                        canonical_url=payload.canonical_url,
                        content_hash=payload.content_hash,
                        language=payload.language,
                        word_count=payload.word_count,
                        paragraph_count=payload.paragraph_count,
                        extract_job_id=str(payload.extract_job_id),
                        processed_at=payload.processed_at,
                        iocs=payload.iocs,
                        entities=payload.entities,
                        tags=payload.tags,
                        attack_techniques=payload.attack_techniques,
                        cve_candidates=payload.cve_candidates,
                        cleaner_provenance=payload.cleaner_provenance,
                    )
                    dispatched = True

            return Stage3RunResult(
                article_id=request.article_id,
                source_id=request.source_id,
                job_id=job.id,
                decision=result.decision,
                ioc_count=counts["ioc_count"],
                entity_count=counts["entity_count"],
                tag_count=counts["tag_count"],
                attack_count=counts["attack_count"],
                dispatched_to_stage4=dispatched,
                skip_reason=result.skip_reason,
            )

        except Exception as exc:
            self._fail_job(job, error=str(exc))
            self._events.create_event(
                job_id=job.id,
                event_kind=JobEventKind.STAGE_ERROR.value,
                stage="extract",
                article_id=request.article_id,
                reason=str(exc)[:500],
            )
            try:
                self._articles.mark_extract_failed(
                    article,
                    error_message=f"stage3:failed:{type(exc).__name__}",
                )
            except Exception:  # noqa: BLE001
                logger.exception("stage3_mark_failed_error", article_id=str(request.article_id))
            raise

    # ------------------------------------------------------------------
    # Core extraction logic
    # ------------------------------------------------------------------

    def _process(self, *, article, request: Stage3ExtractRequest, job_id: UUID) -> Stage3ExtractResult:
        # Gate 1: terminal articles
        is_terminal = article.status in TERMINAL_STATUSES
        if is_terminal and not request.force_reprocess:
            return Stage3ExtractResult(
                article_id=request.article_id,
                source_id=request.source_id,
                job_id=job_id,
                decision=Stage3Decision.SKIPPED_TERMINAL,
                skip_reason="already_terminal",
            )

        # Gate 2: usability
        effective_usability = article.usability_decision or request.usability_decision
        if effective_usability not in {"usable", "degraded"}:
            return Stage3ExtractResult(
                article_id=request.article_id,
                source_id=request.source_id,
                job_id=job_id,
                decision=Stage3Decision.SKIPPED_NOT_USABLE,
                skip_reason=f"usability:{effective_usability}",
            )

        # Gate 3: content
        cleaned_content = request.cleaned_content or (article.cleaned_content or "")
        if not cleaned_content.strip():
            return Stage3ExtractResult(
                article_id=request.article_id,
                source_id=request.source_id,
                job_id=job_id,
                decision=Stage3Decision.FAILED,
                error_message="stage3:cleaned_content_missing",
            )

        # Prepend title for better extraction coverage
        title = (getattr(article, "title", None) or "").strip()
        extraction_text = f"{title}\n\n{cleaned_content}" if title else cleaned_content

        # --- Sub-pipelines ---
        iocs = self._ioc.run(extraction_text)
        entities = self._entity.extract(extraction_text)
        classifications = self._classification.classify(extraction_text)
        attack_mappings = self._attack.map_techniques(extraction_text)

        # CVE candidates
        cve_candidates = sorted({
            r.normalized_value for r in iocs if r.ioc_type.value == "cve"
        })

        return Stage3ExtractResult(
            article_id=request.article_id,
            source_id=request.source_id,
            job_id=job_id,
            decision=Stage3Decision.EXTRACTED,
            iocs=iocs,
            entities=entities,
            classifications=classifications,
            attack_mappings=attack_mappings,
            cve_candidates=cve_candidates,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _build_dispatch_payload(self, article, result: Stage3ExtractResult) -> Stage4DispatchPayload:
        return Stage4DispatchPayload(
            article_id=result.article_id,
            source_id=result.source_id,
            canonical_url=article.canonical_url,
            content_hash=article.content_hash,
            language=article.language,
            word_count=article.word_count,
            paragraph_count=article.paragraph_count,
            extract_job_id=result.job_id,
            processed_at=datetime.now(UTC).isoformat(),
            iocs=[
                {
                    "ioc_type": r.ioc_type.value,
                    "value": r.normalized_value,
                    "context": r.context,
                    "confidence": r.confidence,
                    "extraction_method": r.extraction_method,
                    "is_whitelisted": r.is_whitelisted,
                }
                for r in result.iocs
            ],
            entities=[
                {
                    "entity_type": r.entity_type.value,
                    "value": r.normalized_value,
                    "confidence": r.confidence,
                    "extraction_model": r.extraction_model,
                }
                for r in result.entities
            ],
            tags=[
                {
                    "label": r.label,
                    "score": r.score,
                    "classification_model": r.classification_model,
                }
                for r in result.classifications
            ],
            attack_techniques=[
                {
                    "technique_id": r.technique_id,
                    "technique_name": r.technique_name,
                    "matched_keyword": r.matched_keyword,
                    "mapping_method": r.mapping_method.value,
                    "evidence_span": r.evidence_snippets[0] if r.evidence_snippets else None,
                    "confidence": r.confidence,
                }
                for r in result.attack_mappings
            ],
            cve_candidates=result.cve_candidates,
            cleaner_provenance=article.cleaner_provenance or {},
        )

    def _fail_job(self, job, *, error: str) -> None:
        self._jobs.increment_failed(job)
        self._jobs.fail_job(job, error_message=error)
