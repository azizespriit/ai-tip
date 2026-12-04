"""Pipeline recovery service — reaps stuck jobs and re-dispatches orphaned articles."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import structlog
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.slices.cti.models.ingestion_job import IngestionJob
from app.slices.cti.models.article import CtiArticle
from app.slices.cti.repositories.dead_letter_repository import DeadLetterRepository

logger = structlog.get_logger(__name__)

# Articles stuck in an intermediate status for longer than this are re-dispatched.
_ORPHAN_THRESHOLD_MINUTES = 30
# Jobs stuck in "running" for longer than this are reaped.
_STUCK_JOB_THRESHOLD_MINUTES = 30


def reap_stuck_jobs(db: Session) -> int:
    """Find jobs stuck in 'running' beyond threshold and mark them failed.

    Returns the number of reaped jobs.
    """
    cutoff = datetime.now(UTC) - timedelta(minutes=_STUCK_JOB_THRESHOLD_MINUTES)

    stmt = (
        select(IngestionJob)
        .where(
            IngestionJob.status == "running",
            IngestionJob.heartbeat_at < cutoff,
        )
    )
    stuck_jobs = list(db.execute(stmt).scalars().all())

    # Also catch old jobs that never set a heartbeat
    stmt_no_hb = (
        select(IngestionJob)
        .where(
            IngestionJob.status == "running",
            IngestionJob.heartbeat_at.is_(None),
            IngestionJob.created_at < cutoff,
        )
    )
    stuck_jobs.extend(db.execute(stmt_no_hb).scalars().all())

    seen_ids: set[UUID] = set()
    reaped = 0
    for job in stuck_jobs:
        if job.id in seen_ids:
            continue
        seen_ids.add(job.id)
        job.status = "failed"
        job.error_message = f"reaped:stuck_since:{(job.heartbeat_at or job.created_at).isoformat()}"
        job.completed_at = datetime.now(UTC)
        db.add(job)
        reaped += 1

    if reaped:
        db.commit()
        logger.warning("recovery_stuck_jobs_reaped", count=reaped)
    return reaped


def recover_orphaned_articles(db: Session) -> int:
    """Find articles stuck at intermediate statuses and re-dispatch them.

    An article is considered orphaned if it has been in 'cleaned', 'extracted',
    or 'enriched' status for longer than the threshold without advancing.

    Returns the number of articles re-dispatched.
    """
    cutoff = datetime.now(UTC) - timedelta(minutes=_ORPHAN_THRESHOLD_MINUTES)
    orphan_statuses = ("cleaned", "extracted", "enriched")

    stmt = (
        select(CtiArticle)
        .where(
            CtiArticle.status.in_(orphan_statuses),
            CtiArticle.updated_at < cutoff,
        )
        .limit(50)
    )
    orphans = list(db.execute(stmt).scalars().all())

    dispatched = 0
    dlq = DeadLetterRepository(db)

    for article in orphans:
        try:
            if article.status == "cleaned":
                _redispatch_to_stage3(article)
            elif article.status == "extracted":
                _redispatch_to_stage4(article)
            elif article.status == "enriched":
                _redispatch_to_stage5(article)
            dispatched += 1
            logger.info(
                "recovery_article_redispatched",
                article_id=str(article.id),
                status=article.status,
            )
        except Exception as exc:
            dlq.insert(
                article_id=article.id,
                stage=f"recovery:{article.status}",
                error_type=type(exc).__name__,
                error_message=str(exc)[:500],
                commit=False,
            )
            logger.exception(
                "recovery_article_redispatch_failed",
                article_id=str(article.id),
                status=article.status,
            )

    if dispatched or orphans:
        db.commit()
        logger.info("recovery_orphan_sweep_done", found=len(orphans), dispatched=dispatched)
    return dispatched


def _redispatch_to_stage3(article: CtiArticle) -> None:
    from app.slices.cti.workers.extract_tasks import stage3_extract_article

    stage3_extract_article.send(
        article_id=str(article.id),
        source_id=str(article.source_id),
        artifact_id="",  # Not needed for re-dispatch
        canonical_url=article.canonical_url,
        content_hash=article.content_hash or "",
        language=article.language or "en",
        word_count=article.word_count or 0,
        paragraph_count=article.paragraph_count or 0,
        is_probably_truncated=article.is_probably_truncated or False,
        usability_decision=article.usability_decision or "usable",
        cleaned_content=article.cleaned_content or "",
        content_kind=article.content_kind or "html_article",
        cleaner_provenance=article.cleaner_provenance or {},
    )


def _redispatch_to_stage4(article: CtiArticle) -> None:
    from app.slices.cti.workers.enrich_tasks import stage4_enrich_article

    stage4_enrich_article.send(
        article_id=str(article.id),
        source_id=str(article.source_id),
        canonical_url=article.canonical_url,
        content_hash=article.content_hash,
        language=article.language,
        word_count=article.word_count,
        paragraph_count=article.paragraph_count,
        extract_job_id=str(article.id),  # Best-effort placeholder
        processed_at=datetime.now(UTC).isoformat(),
        iocs=[],
        entities=[],
        tags=[],
        attack_techniques=[],
        cve_candidates=[],
        cleaner_provenance=article.cleaner_provenance or {},
    )


def _redispatch_to_stage5(article: CtiArticle) -> None:
    from app.slices.cti.workers.embed_tasks import stage5_embed_article

    stage5_embed_article.send(
        article_id=str(article.id),
        source_id=str(article.source_id),
        canonical_url=article.canonical_url,
        content_hash=article.content_hash,
        language=article.language,
        word_count=article.word_count,
        paragraph_count=article.paragraph_count,
        enrich_job_id=str(article.id),  # Best-effort placeholder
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
    )
