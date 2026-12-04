"""Stage-1 ingestion orchestrator."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

import structlog

from app.slices.cti.dto.fetch_dto import RawArtifactCandidate, Stage2DispatchPayload
from app.slices.cti.enums import FetchDecision, FetchStatus, JobEventKind, RejectionReason
from app.slices.cti.models import CtiSource, IngestionJob
from app.slices.cti.repositories import (
    ArticleRepository,
    IngestionJobEventRepository,
    IngestionJobRepository,
    RawArtifactRepository,
    SourceRepository,
)
from app.slices.cti.repositories.raw_artifact_repository import DuplicateRawArtifactError
from app.slices.cti.services.fetch import ApiFetchService, FeedFetchService, SourceSchedulerService, normalize_url
from app.slices.cti.services.fetch.content_classifier_service import ContentClassifierService
from app.slices.cti.services.fetch.fetch_decision_service import FetchDecisionService
from app.slices.cti.services.orchestration.article_pipeline_service import ArticlePipelineService
from app.slices.cti.services.orchestration.retry_policy_service import TerminalFetchError, run_with_retry
from app.slices.cti.services.shared import (
    CircuitBreakerService,
    DeduplicationService,
    IdempotencyService,
    Stage1MetricsService,
)

logger = structlog.get_logger(__name__)


@dataclass(slots=True)
class IngestionRunSummary:
    source_id: UUID
    job_id: UUID
    fetched: int
    processed: int
    failed: int
    status: str


class IngestionOrchestrator:
    def __init__(
        self,
        *,
        source_repository: SourceRepository,
        ingestion_job_repository: IngestionJobRepository,
        article_repository: ArticleRepository,
        raw_artifact_repository: RawArtifactRepository,
        job_event_repository: IngestionJobEventRepository,
        feed_fetch_service: FeedFetchService,
        api_fetch_service: ApiFetchService,
        source_scheduler_service: SourceSchedulerService,
        idempotency_service: IdempotencyService,
        deduplication_service: DeduplicationService,
        circuit_breaker_service: CircuitBreakerService,
        metrics_service: Stage1MetricsService,
        article_pipeline_service: ArticlePipelineService,
        fetch_decision_service: FetchDecisionService,
        content_classifier_service: ContentClassifierService,
    ) -> None:
        self.source_repository = source_repository
        self.ingestion_job_repository = ingestion_job_repository
        self.article_repository = article_repository
        self.raw_artifact_repository = raw_artifact_repository
        self.job_event_repository = job_event_repository
        self.feed_fetch_service = feed_fetch_service
        self.api_fetch_service = api_fetch_service
        self.source_scheduler_service = source_scheduler_service
        self.idempotency_service = idempotency_service
        self.deduplication_service = deduplication_service
        self.circuit_breaker_service = circuit_breaker_service
        self.metrics_service = metrics_service
        self.article_pipeline_service = article_pipeline_service
        self.fetch_decision_service = fetch_decision_service
        self.content_classifier_service = content_classifier_service

    # ── Public API ──────────────────────────────────────────────

    def get_due_source_ids(self) -> list[UUID]:
        sources = self.source_repository.list_due_sources()
        eligible = self.source_scheduler_service.select_eligible_sources(sources)
        return [source.id for source in eligible]

    def run_source_by_id(self, source_id: UUID) -> IngestionRunSummary:
        source = self.source_repository.get_source_by_id(source_id)
        if source is None:
            raise TerminalFetchError(f"CTI source '{source_id}' not found")
        return self.run_source(source)

    def run_source(self, source: CtiSource) -> IngestionRunSummary:
        source_id_str = str(source.id)
        if not self.idempotency_service.acquire_source_lock(source_id_str):
            raise TerminalFetchError(f"Source '{source_id_str}' is already locked by another run")

        job = self.ingestion_job_repository.create_fetch_job(source_id=source.id)
        job_id_str = str(job.id)
        self.metrics_service.source_start(source_id=source_id_str, job_id=job_id_str)

        try:
            candidates = run_with_retry(lambda: self._fetch_candidates(source))
            for candidate in candidates:
                self.ingestion_job_repository.increment_fetched(job)
                try:
                    self._process_candidate(source=source, job=job, candidate=candidate)
                except DuplicateRawArtifactError as exc:
                    self._finalize_candidate(
                        source=source,
                        job=job,
                        candidate=candidate,
                        decision=FetchDecision.REJECT,
                        reason=f"db_unique:{RejectionReason.DUPLICATE_SOURCE_ITEM}",
                        counter="processed",
                        artifact_override=exc.artifact,
                    )

            self.ingestion_job_repository.complete_job(job)
            self.source_repository.update_source(source, last_fetched_at=datetime.now(UTC))
            self.circuit_breaker_service.record_success(source_id_str)
        except Exception as exc:  # noqa: BLE001
            logger.exception("cti_stage1_source_failed", source_id=source_id_str, job_id=job_id_str, error=str(exc))
            self.ingestion_job_repository.fail_job(job, error_message=str(exc))
            self.circuit_breaker_service.record_failure(source_id_str)
        finally:
            self.metrics_service.source_complete(
                source_id=source_id_str,
                job_id=job_id_str,
                fetched=job.articles_fetched,
                processed=job.articles_processed,
                failed=job.articles_failed,
            )
            self.idempotency_service.release_source_lock(source_id_str)

        return IngestionRunSummary(
            source_id=UUID(source_id_str),
            job_id=job.id,
            fetched=job.articles_fetched,
            processed=job.articles_processed,
            failed=job.articles_failed,
            status=job.status,
        )

    # ── Fetch delegation ────────────────────────────────────────

    def _fetch_candidates(self, source: CtiSource) -> list[RawArtifactCandidate]:
        if source.source_type == "rss":
            return self.feed_fetch_service.fetch_source(source)
        if source.source_type == "api":
            return self.api_fetch_service.fetch_source(source)
        return []

    # ── Per-candidate processing ────────────────────────────────

    def _process_candidate(self, *, source: CtiSource, job: IngestionJob, candidate: RawArtifactCandidate) -> None:
        candidate.canonical_url = normalize_url(candidate.canonical_url or candidate.raw_url)

        content_kind = candidate.content_kind or self.content_classifier_service.classify(
            raw_content=candidate.raw_content,
            summary=candidate.summary,
            raw_payload=candidate.raw_payload,
            content_type=candidate.content_type,
        )
        candidate.content_kind = content_kind

        dedup = self.deduplication_service.precheck(
            source_id=source.id,
            source_item_id=candidate.source_item_id,
            canonical_url=candidate.canonical_url,
        )

        result = self.fetch_decision_service.decide(
            candidate=candidate, dedup=dedup, content_kind=content_kind,
        )
        candidate.fetch_decision = result.decision

        if result.decision == FetchDecision.REJECT:
            candidate.fetch_status = FetchStatus.REJECTED
            candidate.rejection_reason = result.rejection_reason
            self._finalize_candidate(
                source=source, job=job, candidate=candidate,
                decision=result.decision, reason=result.reason, counter="failed",
            )
            return

        if result.decision == FetchDecision.PARK:
            candidate.fetch_status = FetchStatus.SUCCESS
            self._finalize_candidate(
                source=source, job=job, candidate=candidate,
                decision=result.decision, reason=result.reason, counter="processed",
            )
            return

        # FetchDecision.PROCESS → create article + dispatch Stage 2
        self._process_and_dispatch(source=source, job=job, candidate=candidate, reason=result.reason)

    # ── Article creation + Stage-2 dispatch ─────────────────────

    def _process_and_dispatch(
        self,
        *,
        source: CtiSource,
        job: IngestionJob,
        candidate: RawArtifactCandidate,
        reason: str,
    ) -> None:
        item_lock = self.idempotency_service.acquire_item_lock(
            str(source.id), candidate.source_item_id, candidate.canonical_url,
        )
        if not item_lock:
            candidate.fetch_status = FetchStatus.SKIPPED
            candidate.rejection_reason = RejectionReason.ITEM_LOCK_HELD
            self._finalize_candidate(
                source=source, job=job, candidate=candidate,
                decision=FetchDecision.REJECT, reason="item_lock_held", counter="processed",
            )
            return

        try:
            artifact = self._persist_artifact(source=source, job=job, candidate=candidate, article_id=None)

            article = self.article_repository.create_raw_article(
                source_id=source.id,
                source_item_id=candidate.source_item_id,
                title=candidate.title or "Untitled",
                raw_url=candidate.raw_url or candidate.canonical_url,
                canonical_url=candidate.canonical_url,
                summary=candidate.summary,
                raw_content=candidate.raw_content,
                published_at=candidate.published_at,
                fetched_at=candidate.fetched_at,
            )

            self.raw_artifact_repository.attach_article(
                artifact, article_id=article.id, dispatch_to_stage2=True,
            )

            payload = Stage2DispatchPayload(
                article_id=article.id,
                artifact_id=artifact.id,
                source_id=source.id,
                canonical_url=article.canonical_url,
                content_kind=candidate.content_kind,
                fetched_at=article.fetched_at,
            )

            self.ingestion_job_repository.increment_processed(job)

            self.job_event_repository.create_event(
                job_id=job.id,
                article_id=article.id,
                artifact_id=artifact.id,
                event_kind=JobEventKind.ITEM_DISPATCHED,
                stage="stage1",
                decision=FetchDecision.PROCESS,
                reason=reason,
            )

            self.article_pipeline_service.dispatch_stage2_clean(
                article_id=payload.article_id,
                artifact_id=payload.artifact_id,
                source_id=payload.source_id,
                canonical_url=payload.canonical_url,
                fetched_at=payload.fetched_at,
            )

            self.metrics_service.item_event(
                source_id=str(source.id),
                job_id=str(job.id),
                artifact_id=str(artifact.id),
                canonical_url=article.canonical_url,
                http_status=candidate.http_status,
                fetch_status=FetchStatus.SUCCESS,
            )
        finally:
            self.idempotency_service.release_item_lock(
                str(source.id), candidate.source_item_id, candidate.canonical_url,
            )

    # ── Shared finalization ─────────────────────────────────────

    def _finalize_candidate(
        self,
        *,
        source: CtiSource,
        job: IngestionJob,
        candidate: RawArtifactCandidate,
        decision: FetchDecision,
        reason: str,
        counter: str,
        artifact_override=None,
    ) -> None:
        artifact = artifact_override or self._persist_artifact(
            source=source, job=job, candidate=candidate, article_id=None,
        )
        artifact_id = artifact.id if artifact else None

        if counter == "processed":
            self.ingestion_job_repository.increment_processed(job)
        else:
            self.ingestion_job_repository.increment_failed(job)

        event_kind = (
            JobEventKind.ITEM_REJECTED if decision == FetchDecision.REJECT
            else JobEventKind.ITEM_PARKED if decision == FetchDecision.PARK
            else JobEventKind.ITEM_PROCESSED
        )
        self.job_event_repository.create_event(
            job_id=job.id,
            artifact_id=artifact_id,
            event_kind=event_kind,
            stage="stage1",
            decision=decision,
            reason=reason,
            metadata={"rejection_reason": candidate.rejection_reason} if candidate.rejection_reason else None,
        )

        self.metrics_service.item_event(
            source_id=str(source.id),
            job_id=str(job.id),
            artifact_id=str(artifact_id) if artifact_id else "unknown",
            canonical_url=candidate.canonical_url,
            http_status=candidate.http_status,
            fetch_status=candidate.fetch_status,
            failure_class=candidate.rejection_reason,
        )

        logger.info(
            "cti_stage1_item_decision",
            source_id=str(source.id),
            job_id=str(job.id),
            artifact_id=str(artifact_id) if artifact_id else None,
            decision=decision,
            reason=reason,
            canonical_url=candidate.canonical_url,
        )

    # ── Persistence ─────────────────────────────────────────────

    def _persist_artifact(
        self,
        *,
        source: CtiSource,
        job: IngestionJob,
        candidate: RawArtifactCandidate,
        article_id: UUID | None,
    ):
        return self.raw_artifact_repository.create_artifact(
            source_id=source.id,
            ingestion_job_id=job.id,
            article_id=article_id,
            source_type=source.source_type,
            source_name=source.name,
            source_item_id=candidate.source_item_id,
            raw_url=candidate.raw_url,
            canonical_url=candidate.canonical_url,
            title=candidate.title,
            summary=candidate.summary,
            raw_content=candidate.raw_content,
            raw_payload=candidate.raw_payload,
            content_type=candidate.content_type,
            http_status=candidate.http_status,
            fetch_status=candidate.fetch_status,
            rejection_reason=candidate.rejection_reason,
            error_message=candidate.error_message,
            dispatch_to_stage2=bool(article_id),
            fetched_at=candidate.fetched_at,
        )
