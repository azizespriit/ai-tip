"""Stage handoff dispatch helpers with dead-letter fallback."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

import structlog

logger = structlog.get_logger(__name__)


def _dead_letter_on_dispatch_failure(
    *,
    article_id: str,
    stage: str,
    error: Exception,
    payload: dict,
) -> None:
    """Best-effort write to DLQ when dispatch to next stage fails."""
    try:
        from app.core.db.session import SessionLocal
        from app.slices.cti.repositories.dead_letter_repository import DeadLetterRepository

        db = SessionLocal()
        try:
            dlq = DeadLetterRepository(db)
            dlq.insert(
                article_id=UUID(article_id) if article_id else None,
                stage=stage,
                error_type=type(error).__name__,
                error_message=str(error)[:500],
                payload_json=payload,
            )
        finally:
            db.close()
    except Exception:
        logger.exception("dead_letter_write_failed", article_id=article_id, stage=stage)


class ArticlePipelineService:
    def dispatch_stage2_clean(
        self,
        *,
        article_id: UUID,
        artifact_id: UUID,
        source_id: UUID,
        canonical_url: str,
        fetched_at: datetime,
    ) -> None:
        from app.slices.cti.workers.clean_tasks import stage2_clean_article

        payload = dict(
            article_id=str(article_id),
            artifact_id=str(artifact_id),
            source_id=str(source_id),
            canonical_url=canonical_url,
            fetched_at=fetched_at.isoformat(),
        )
        try:
            stage2_clean_article.send(**payload)
        except Exception as exc:
            logger.exception("dispatch_stage2_failed", article_id=str(article_id))
            _dead_letter_on_dispatch_failure(
                article_id=str(article_id), stage="stage2", error=exc, payload=payload,
            )
            raise

    def dispatch_stage3_extract(
        self,
        *,
        article_id: UUID,
        source_id: UUID,
        artifact_id: UUID,
        canonical_url: str,
        content_hash: str,
        language: str,
        word_count: int,
        paragraph_count: int,
        is_probably_truncated: bool,
        usability_decision: str,
        cleaned_content: str,
        content_kind: str,
        cleaner_provenance: dict | None,
    ) -> None:
        from app.slices.cti.workers.extract_tasks import stage3_extract_article

        payload = dict(
            article_id=str(article_id),
            source_id=str(source_id),
            artifact_id=str(artifact_id),
            canonical_url=canonical_url,
            content_hash=content_hash,
            language=language,
            word_count=word_count,
            paragraph_count=paragraph_count,
            is_probably_truncated=is_probably_truncated,
            usability_decision=usability_decision,
            cleaned_content=cleaned_content,
            content_kind=content_kind,
            cleaner_provenance=cleaner_provenance or {},
        )
        try:
            stage3_extract_article.send(**payload)
        except Exception as exc:
            logger.exception("dispatch_stage3_failed", article_id=str(article_id))
            _dead_letter_on_dispatch_failure(
                article_id=str(article_id), stage="stage3", error=exc, payload=payload,
            )
            raise

    def dispatch_stage4_enrich(
        self,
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
        from app.slices.cti.workers.enrich_tasks import stage4_enrich_article

        payload = dict(
            article_id=article_id,
            source_id=source_id,
            canonical_url=canonical_url,
            content_hash=content_hash,
            language=language,
            word_count=word_count,
            paragraph_count=paragraph_count,
            extract_job_id=extract_job_id,
            processed_at=processed_at,
            iocs=iocs,
            entities=entities,
            tags=tags,
            attack_techniques=attack_techniques,
            cve_candidates=cve_candidates,
            cleaner_provenance=cleaner_provenance or {},
        )
        try:
            stage4_enrich_article.send(**payload)
        except Exception as exc:
            logger.exception("dispatch_stage4_failed", article_id=article_id)
            _dead_letter_on_dispatch_failure(
                article_id=article_id, stage="stage4", error=exc, payload=payload,
            )
            raise

    def dispatch_stage5_embed(
        self,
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
        iocs: list[dict] | None = None,
        entities: list[dict] | None = None,
        tags: list[dict] | None = None,
        attack_techniques: list[dict] | None = None,
        extract_job_id: str | None = None,
        cleaner_provenance: dict | None = None,
    ) -> None:
        from app.slices.cti.workers.embed_tasks import stage5_embed_article

        payload = dict(
            article_id=article_id,
            source_id=source_id,
            canonical_url=canonical_url,
            content_hash=content_hash,
            language=language,
            word_count=word_count,
            paragraph_count=paragraph_count,
            enrich_job_id=enrich_job_id,
            processed_at=processed_at,
            enrichment_status=enrichment_status,
            cves=cves,
            correlation_summary=correlation_summary,
            iocs=iocs or [],
            entities=entities or [],
            tags=tags or [],
            attack_techniques=attack_techniques or [],
            extract_job_id=extract_job_id,
            cleaner_provenance=cleaner_provenance or {},
        )
        try:
            stage5_embed_article.send(**payload)
        except Exception as exc:
            logger.exception("dispatch_stage5_failed", article_id=article_id)
            _dead_letter_on_dispatch_failure(
                article_id=article_id, stage="stage5", error=exc, payload=payload,
            )
            raise
