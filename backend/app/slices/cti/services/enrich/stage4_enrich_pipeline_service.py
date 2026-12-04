"""Stage-4 CVE enrich/correlation pipeline orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import structlog

from app.slices.cti.dto.enrich_dto import PerCveResult, Stage4ProcessResult, Stage5DispatchPayload
from app.slices.cti.enums import JobEventKind, Stage4Decision
from app.slices.cti.repositories import (
    ArticleCveRepository,
    ArticleRepository,
    CveRepository,
    IngestionJobEventRepository,
    IngestionJobRepository,
)
from app.slices.cti.services.enrich.cve_discovery_service import CveDiscoveryService
from app.slices.cti.services.enrich.cve_merge_service import CveMergeService
from app.slices.cti.services.enrich.enrichment_result_builder import EnrichmentResultBuilder
from app.slices.cti.services.enrich.epss_enrichment_service import EpssEnrichmentService
from app.slices.cti.services.enrich.kev_match_service import KevMatchService
from app.slices.cti.services.enrich.nvd_enrichment_service import NvdEnrichmentService
from app.slices.cti.services.orchestration.article_pipeline_service import ArticlePipelineService

logger = structlog.get_logger(__name__)

TERMINAL_STATUSES: frozenset[str] = frozenset({"enriched", "embedded"})


@dataclass(slots=True)
class Stage4EnrichRequest:
    article_id: UUID
    source_id: UUID
    canonical_url: str
    content_hash: str | None
    language: str | None
    word_count: int | None
    paragraph_count: int | None
    extract_job_id: UUID
    processed_at: str
    iocs: list[dict]
    entities: list[dict]
    tags: list[dict]
    attack_techniques: list[dict]
    cve_candidates: list[str]
    cleaner_provenance: dict


@dataclass(slots=True)
class Stage4RunResult:
    article_id: UUID
    source_id: UUID
    job_id: UUID
    status: str
    cve_count: int
    dispatched_to_stage5: bool
    partial: bool
    skip_reason: str | None


class Stage4EnrichPipelineService:
    def __init__(
        self,
        *,
        article_repository: ArticleRepository,
        cve_repository: CveRepository,
        article_cve_repository: ArticleCveRepository,
        ingestion_job_repository: IngestionJobRepository,
        ingestion_job_event_repository: IngestionJobEventRepository,
        discovery_service: CveDiscoveryService,
        nvd_service: NvdEnrichmentService,
        epss_service: EpssEnrichmentService,
        kev_service: KevMatchService,
        merge_service: CveMergeService,
        result_builder: EnrichmentResultBuilder,
        article_pipeline_service: ArticlePipelineService,
    ) -> None:
        self.article_repository = article_repository
        self.cve_repository = cve_repository
        self.article_cve_repository = article_cve_repository
        self.ingestion_job_repository = ingestion_job_repository
        self._events = ingestion_job_event_repository
        self.discovery_service = discovery_service
        self.nvd_service = nvd_service
        self.epss_service = epss_service
        self.kev_service = kev_service
        self.merge_service = merge_service
        self.result_builder = result_builder
        self.article_pipeline_service = article_pipeline_service

    def run(self, request: Stage4EnrichRequest) -> Stage4RunResult:
        job = self.ingestion_job_repository.create_enrich_job(source_id=request.source_id)
        self.ingestion_job_repository.increment_fetched(job)

        article = self.article_repository.get_article_by_id(request.article_id)
        if article is None:
            message = "stage4:persist:not_found"
            self.ingestion_job_repository.increment_failed(job)
            self.ingestion_job_repository.fail_job(job, error_message=message)
            raise ValueError(message)

        try:
            result = self._process(article=article, request=request, job_id=job.id)

            event_kind = (
                JobEventKind.ITEM_ENRICHED
                if result.decision in {Stage4Decision.ENRICHED, Stage4Decision.ENRICHED_PARTIAL}
                else JobEventKind.ITEM_ENRICH_SKIPPED
            )
            self._events.create_event(
                job_id=job.id,
                event_kind=event_kind.value,
                stage="enrich",
                article_id=request.article_id,
                decision=result.decision.value,
                reason=result.skip_reason,
                metadata={
                    "cve_count": result.cve_count,
                    "partial": result.partial,
                    "dispatched_to_stage5": result.dispatched_to_stage5,
                },
            )

            self.ingestion_job_repository.increment_processed(job)
            self.ingestion_job_repository.complete_job(job)
            return Stage4RunResult(
                article_id=article.id,
                source_id=article.source_id,
                job_id=job.id,
                status=article.status,
                cve_count=result.cve_count,
                dispatched_to_stage5=result.dispatched_to_stage5,
                partial=result.partial,
                skip_reason=result.skip_reason,
            )
        except Exception as exc:  # noqa: BLE001
            self.ingestion_job_repository.increment_failed(job)
            self.ingestion_job_repository.fail_job(job, error_message=str(exc))
            self._events.create_event(
                job_id=job.id,
                event_kind=JobEventKind.STAGE_ERROR.value,
                stage="enrich",
                article_id=request.article_id,
                reason=str(exc)[:500],
            )
            logger.exception(
                "cti_stage4_enrich_failed",
                article_id=str(request.article_id),
                source_id=str(request.source_id),
                job_id=str(job.id),
                error=str(exc),
            )
            try:
                self.article_repository.mark_enrich_failed(
                    article,
                    error_message=f"stage4:failed:{type(exc).__name__}",
                )
            except Exception:  # noqa: BLE001
                logger.exception("cti_stage4_mark_failed_error", article_id=str(request.article_id))
            raise

    # ------------------------------------------------------------------
    # Core enrichment logic
    # ------------------------------------------------------------------

    def _process(self, *, article, request: Stage4EnrichRequest, job_id: UUID) -> Stage4ProcessResult:
        # Gate: terminal articles
        if article.status in TERMINAL_STATUSES:
            return Stage4ProcessResult(
                decision=Stage4Decision.SKIPPED_TERMINAL,
                cve_count=0,
                skip_reason="already_terminal",
            )

        discovered_cves = self.discovery_service.discover(
            cve_candidates=request.cve_candidates,
            iocs=request.iocs,
        )

        # Gate: no CVEs to enrich — still dispatch to Stage 5 for embedding
        if not discovered_cves:
            self.article_repository.mark_enriched(article, commit=True)
            payload = self.result_builder.build_stage5_payload(
                article=article,
                job_id=job_id,
                cves=[],
                iocs=request.iocs,
                entities=request.entities,
                tags=request.tags,
                attack_techniques=request.attack_techniques,
                extract_job_id=str(request.extract_job_id),
                cleaner_provenance=request.cleaner_provenance,
            )
            self.article_pipeline_service.dispatch_stage5_embed(
                article_id=payload.article_id,
                source_id=payload.source_id,
                canonical_url=payload.canonical_url,
                content_hash=payload.content_hash,
                language=payload.language,
                word_count=payload.word_count,
                paragraph_count=payload.paragraph_count,
                enrich_job_id=payload.enrich_job_id,
                processed_at=payload.processed_at,
                enrichment_status=payload.enrichment_status,
                cves=payload.cves,
                correlation_summary=payload.correlation_summary,
                iocs=payload.iocs,
                entities=payload.entities,
                tags=payload.tags,
                attack_techniques=payload.attack_techniques,
                extract_job_id=payload.extract_job_id,
                cleaner_provenance=payload.cleaner_provenance,
            )
            return Stage4ProcessResult(
                decision=Stage4Decision.SKIPPED_NO_CVES,
                cve_count=0,
                dispatched_to_stage5=True,
                skip_reason="no_cves_discovered",
            )

        db = self.article_repository.db
        cve_results: list[PerCveResult] = []
        persisted_cves = []

        # Per-CVE enrichment with error isolation
        for cve_id in discovered_cves:
            cve_result = self._enrich_single_cve(
                cve_id=cve_id,
                article=article,
                job_id=job_id,
            )
            cve_results.append(cve_result)
            if cve_result.persisted_cve is not None:
                persisted_cves.append(cve_result.persisted_cve)

        succeeded = [r for r in cve_results if r.status != "error"]
        failed = [r for r in cve_results if r.status == "error"]
        has_degraded = any(r.is_degraded for r in cve_results)

        if not succeeded:
            # All CVEs failed — rollback and mark article failed
            db.rollback()
            error_summary = "; ".join(f"{r.cve_id}:{r.error_message}" for r in failed)
            self.article_repository.mark_enrich_failed(
                article,
                error_message=f"stage4:all_cves_failed:{error_summary[:400]}",
            )
            return Stage4ProcessResult(
                decision=Stage4Decision.FAILED,
                cve_count=0,
                cve_results=cve_results,
                skip_reason="all_cves_failed",
            )

        # At least one CVE succeeded — commit and mark enriched
        self.article_repository.mark_enriched(article, commit=False)
        db.commit()

        is_partial = bool(failed) or has_degraded
        decision = Stage4Decision.ENRICHED_PARTIAL if is_partial else Stage4Decision.ENRICHED

        # Build and dispatch Stage 5 payload
        payload = self.result_builder.build_stage5_payload(
            article=article,
            job_id=job_id,
            cves=persisted_cves,
            iocs=request.iocs,
            entities=request.entities,
            tags=request.tags,
            attack_techniques=request.attack_techniques,
            extract_job_id=str(request.extract_job_id),
            cleaner_provenance=request.cleaner_provenance,
            is_partial=is_partial,
        )
        self.article_pipeline_service.dispatch_stage5_embed(
            article_id=payload.article_id,
            source_id=payload.source_id,
            canonical_url=payload.canonical_url,
            content_hash=payload.content_hash,
            language=payload.language,
            word_count=payload.word_count,
            paragraph_count=payload.paragraph_count,
            enrich_job_id=payload.enrich_job_id,
            processed_at=payload.processed_at,
            enrichment_status=payload.enrichment_status,
            cves=payload.cves,
            correlation_summary=payload.correlation_summary,
            iocs=payload.iocs,
            entities=payload.entities,
            tags=payload.tags,
            attack_techniques=payload.attack_techniques,
            extract_job_id=payload.extract_job_id,
            cleaner_provenance=payload.cleaner_provenance,
        )

        return Stage4ProcessResult(
            decision=decision,
            cve_count=len(persisted_cves),
            cve_results=cve_results,
            dispatched_to_stage5=True,
            partial=is_partial,
        )

    # ------------------------------------------------------------------
    # Per-CVE enrichment with isolation
    # ------------------------------------------------------------------

    def _enrich_single_cve(self, *, cve_id: str, article, job_id: UUID) -> PerCveResult:
        try:
            existing_cve = self.cve_repository.get_by_cve_id(cve_id=cve_id)

            nvd_result = self.nvd_service.enrich(cve_id=cve_id)
            epss_result = self.epss_service.enrich(cve_id=cve_id, existing_cve=existing_cve)
            kev_result = self.kev_service.match(cve_id=cve_id, existing_cve=existing_cve)

            is_degraded = (
                nvd_result.provenance.is_degraded_or_error()
                or epss_result.provenance.is_degraded_or_error()
                or kev_result.provenance.is_degraded_or_error()
            )

            merged = self.merge_service.merge(
                cve_id=cve_id,
                existing=existing_cve,
                nvd=nvd_result,
                epss=epss_result,
                kev=kev_result,
            )

            row = self.cve_repository.upsert(payload=merged.to_upsert_dict(), commit=False)
            self.article_cve_repository.ensure_link(article_id=article.id, cve_id=row.id, commit=False)

            self._events.create_event(
                job_id=job_id,
                event_kind=JobEventKind.ITEM_CVE_ENRICHED.value,
                stage="enrich",
                article_id=article.id,
                decision="ok" if not is_degraded else "partial",
                metadata={
                    "cve_id": cve_id,
                    "nvd_status": nvd_result.provenance.status,
                    "epss_status": epss_result.provenance.status,
                    "kev_status": kev_result.provenance.status,
                },
            )

            return PerCveResult(
                cve_id=cve_id,
                status="partial" if is_degraded else "ok",
                persisted_cve=row,
                is_degraded=is_degraded,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "cti_stage4_cve_enrich_failed",
                cve_id=cve_id,
                article_id=str(article.id),
                error=str(exc),
            )
            self._events.create_event(
                job_id=job_id,
                event_kind=JobEventKind.ITEM_CVE_ENRICH_FAILED.value,
                stage="enrich",
                article_id=article.id,
                reason=str(exc)[:500],
                metadata={"cve_id": cve_id},
            )
            return PerCveResult(
                cve_id=cve_id,
                status="error",
                error_message=str(exc),
            )
