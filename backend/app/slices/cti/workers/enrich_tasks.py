"""Stage-4 enrich actors (article enrichment + EPSS refresh)."""

from __future__ import annotations

from contextlib import contextmanager
from uuid import UUID

import dramatiq
import structlog

from app.core.db.session import SessionLocal
from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401
from app.slices.cti.clients import EpssClient, KevClient, NvdClient
from app.slices.cti.repositories import (
    ArticleCveRepository,
    ArticleRepository,
    CveRepository,
    IngestionJobEventRepository,
    IngestionJobRepository,
    RawArtifactRepository,
    SourceRepository,
)
from app.slices.cti.services.enrich import (
    CveDiscoveryService,
    CveMergeService,
    EnrichmentCacheService,
    EnrichmentResultBuilder,
    EpssEnrichmentService,
    KevMatchService,
    NvdEnrichmentService,
    Stage4EnrichPipelineService,
    Stage4EnrichRequest,
)
from app.slices.cti.services.orchestration import ArticlePipelineService
from app.slices.cti.workers.queues import ENRICHMENT_QUEUE

logger = structlog.get_logger(__name__)


@contextmanager
def _db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _build_pipeline(db) -> Stage4EnrichPipelineService:
    source_repository = SourceRepository(db)
    cache_service = EnrichmentCacheService()
    return Stage4EnrichPipelineService(
        article_repository=ArticleRepository(db),
        cve_repository=CveRepository(db),
        article_cve_repository=ArticleCveRepository(db),
        ingestion_job_repository=IngestionJobRepository(db),
        ingestion_job_event_repository=IngestionJobEventRepository(db),
        discovery_service=CveDiscoveryService(),
        nvd_service=NvdEnrichmentService(nvd_client=NvdClient()),
        epss_service=EpssEnrichmentService(
            epss_client=EpssClient(),
            source_repository=source_repository,
            cache_service=cache_service,
        ),
        kev_service=KevMatchService(
            raw_artifact_repository=RawArtifactRepository(db),
            source_repository=source_repository,
            kev_client=KevClient(),
            cache_service=cache_service,
        ),
        merge_service=CveMergeService(),
        result_builder=EnrichmentResultBuilder(),
        article_pipeline_service=ArticlePipelineService(),
    )


@dramatiq.actor(queue_name=ENRICHMENT_QUEUE, max_retries=2, min_backoff=30_000, max_backoff=300_000, time_limit=900_000)
def stage4_enrich_article(
    *,
    article_id: str,
    source_id: str,
    canonical_url: str,
    content_hash: str | None,
    language: str | None,
    word_count: int | None,
    paragraph_count: int | None,
    extract_job_id: str,
    processed_at: str,
    iocs: list[dict],
    entities: list[dict],
    tags: list[dict],
    attack_techniques: list[dict],
    cve_candidates: list[str],
    cleaner_provenance: dict,
) -> None:
    with _db_session() as db:
        pipeline = _build_pipeline(db)
        result = pipeline.run(
            Stage4EnrichRequest(
                article_id=UUID(article_id),
                source_id=UUID(source_id),
                canonical_url=canonical_url,
                content_hash=content_hash,
                language=language,
                word_count=word_count,
                paragraph_count=paragraph_count,
                extract_job_id=UUID(extract_job_id),
                processed_at=processed_at,
                iocs=iocs or [],
                entities=entities or [],
                tags=tags or [],
                attack_techniques=attack_techniques or [],
                cve_candidates=cve_candidates or [],
                cleaner_provenance=cleaner_provenance or {},
            )
        )
        logger.info(
            "cti_stage4_enrich_completed",
            article_id=article_id,
            source_id=source_id,
            canonical_url=canonical_url,
            content_hash=content_hash,
            language=language,
            word_count=word_count,
            paragraph_count=paragraph_count,
            extract_job_id=extract_job_id,
            processed_at=processed_at,
            job_id=str(result.job_id),
            status=result.status,
            cve_count=result.cve_count,
            partial=result.partial,
            dispatched_to_stage5=result.dispatched_to_stage5,
            skip_reason=result.skip_reason,
        )


@dramatiq.actor(queue_name=ENRICHMENT_QUEUE, max_retries=1, min_backoff=60_000, max_backoff=300_000, time_limit=900_000)
def stage4_refresh_epss_all_cves() -> None:
    with _db_session() as db:
        source_repository = SourceRepository(db)
        cve_repository = CveRepository(db)
        epss_service = EpssEnrichmentService(
            epss_client=EpssClient(),
            source_repository=source_repository,
            cache_service=EnrichmentCacheService(),
        )
        cves = cve_repository.list_all()
        refreshed = 0
        degraded = 0

        for cve in cves:
            result = epss_service.enrich(cve_id=cve.cve_id, existing_cve=cve)
            payload = {
                "cve_id": cve.cve_id,
                "description": cve.description,
                "cvss_base_score": cve.cvss_base_score,
                "cvss_severity": cve.cvss_severity,
                "epss_score": result.epss_score,
                "epss_percentile": result.epss_percentile,
                "in_kev": cve.in_kev,
                "kev_date_added": cve.kev_date_added,
                "nvd_last_modified": cve.nvd_last_modified,
                "cpe_matches": cve.cpe_matches,
                "nvd_provenance": cve.nvd_provenance,
                "epss_provenance": result.provenance.to_dict(),
                "kev_provenance": cve.kev_provenance,
            }
            cve_repository.upsert(payload=payload, commit=False)
            refreshed += 1
            if result.provenance.is_degraded_or_error():
                degraded += 1

        db.commit()
        logger.info(
            "cti_stage4_epss_refresh_completed",
            total=len(cves),
            refreshed=refreshed,
            degraded=degraded,
        )
