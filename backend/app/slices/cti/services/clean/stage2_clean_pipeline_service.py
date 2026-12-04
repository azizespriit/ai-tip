"""Stage-2 clean pipeline orchestration for a single article artifact."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import structlog

from app.slices.cti.models import CtiArticle, CtiRawArtifact, IngestionJob
from app.slices.cti.repositories import ArticleRepository, IngestionJobRepository, RawArtifactRepository
from app.slices.cti.services.clean.article_body_extraction_service import (
    CONTENT_KIND_API_PAYLOAD,
    CONTENT_KIND_POOR_CONTENT,
    ArticleBodyExtractionService,
)
from app.slices.cti.services.clean.content_hash_service import ContentHashService
from app.slices.cti.services.clean.content_quality_service import (
    USABILITY_DEGRADED,
    USABILITY_REJECTED,
    USABILITY_USABLE,
    ContentQualityService,
)
from app.slices.cti.services.clean.language_detection_service import LanguageDetectionService
from app.slices.cti.services.clean.source_specific_cleaning_service import SourceSpecificCleaningService
from app.slices.cti.services.clean.text_normalization_service import TextNormalizationService
from app.slices.cti.services.orchestration.article_pipeline_service import ArticlePipelineService

logger = structlog.get_logger(__name__)

TERMINAL_STATUSES = {"cleaned", "extracted", "enriched", "embedded", "rejected"}


@dataclass(slots=True)
class Stage2RunResult:
    article_id: UUID
    artifact_id: UUID
    job_id: UUID
    status: str
    usability_decision: str | None
    dispatched_to_stage3: bool


class Stage2CleanPipelineService:
    def __init__(
        self,
        *,
        article_repository: ArticleRepository,
        raw_artifact_repository: RawArtifactRepository,
        ingestion_job_repository: IngestionJobRepository,
        extraction_service: ArticleBodyExtractionService,
        normalization_service: TextNormalizationService,
        source_specific_cleaning_service: SourceSpecificCleaningService,
        language_detection_service: LanguageDetectionService,
        quality_service: ContentQualityService,
        content_hash_service: ContentHashService,
        article_pipeline_service: ArticlePipelineService,
    ) -> None:
        self.article_repository = article_repository
        self.raw_artifact_repository = raw_artifact_repository
        self.ingestion_job_repository = ingestion_job_repository
        self.extraction_service = extraction_service
        self.normalization_service = normalization_service
        self.source_specific_cleaning_service = source_specific_cleaning_service
        self.language_detection_service = language_detection_service
        self.quality_service = quality_service
        self.content_hash_service = content_hash_service
        self.article_pipeline_service = article_pipeline_service

    def run(self, *, article_id: UUID, artifact_id: UUID, source_id: UUID) -> Stage2RunResult:
        job = self.ingestion_job_repository.create_clean_job(source_id=source_id)
        self.ingestion_job_repository.increment_fetched(job)

        article = self.article_repository.get_article_by_id(article_id)
        artifact = self.raw_artifact_repository.get_by_id(artifact_id)
        if article is None or artifact is None:
            message = "stage2:persist:not_found"
            self.ingestion_job_repository.increment_failed(job)
            self.ingestion_job_repository.fail_job(job, error_message=message)
            raise ValueError(message)

        try:
            result = self._process_article(article=article, artifact=artifact, job=job)
            self.ingestion_job_repository.complete_job(job)
            return result
        except Exception as exc:  # noqa: BLE001
            self.ingestion_job_repository.increment_failed(job)
            self.ingestion_job_repository.fail_job(job, error_message=str(exc))
            logger.exception(
                "cti_stage2_clean_failed",
                article_id=str(article_id),
                artifact_id=str(artifact_id),
                source_id=str(source_id),
                job_id=str(job.id),
                error=str(exc),
            )
            try:
                if article is not None:
                    self.article_repository.mark_clean_failed(article, clean_error=f"stage2:failed:{type(exc).__name__}")
            except Exception:  # noqa: BLE001
                logger.exception("cti_stage2_mark_failed_error", article_id=str(article_id))
            raise

    def _process_article(self, *, article: CtiArticle, artifact: CtiRawArtifact, job: IngestionJob) -> Stage2RunResult:
        if article.status in TERMINAL_STATUSES and article.cleaned_content:
            self.ingestion_job_repository.increment_processed(job)
            return Stage2RunResult(
                article_id=article.id,
                artifact_id=artifact.id,
                job_id=job.id,
                status=article.status,
                usability_decision=article.usability_decision,
                dispatched_to_stage3=False,
            )

        canonical_match = self.article_repository.get_article_by_canonical_url(article.canonical_url)
        if canonical_match is not None and canonical_match.id != article.id:
            updated = self.article_repository.update_clean_result(
                article,
                cleaned_content=None,
                content_hash=None,
                language=None,
                word_count=None,
                paragraph_count=None,
                content_kind=None,
                is_probably_truncated=None,
                cti_keyword_density=None,
                usability_decision=USABILITY_REJECTED,
                clean_error="dedup:duplicate_canonical_url",
                cleaner_provenance={"fallback_path": [], "cleaner_used": "none"},
                status="rejected",
            )
            self.ingestion_job_repository.increment_processed(job)
            return Stage2RunResult(
                article_id=updated.id,
                artifact_id=artifact.id,
                job_id=job.id,
                status=updated.status,
                usability_decision=updated.usability_decision,
                dispatched_to_stage3=False,
            )

        content_kind = self.extraction_service.detect_content_kind(
            raw_content=article.raw_content or artifact.raw_content,
            summary=artifact.summary,
            raw_payload=artifact.raw_payload,
            content_type=artifact.content_type,
        )
        if content_kind in {CONTENT_KIND_API_PAYLOAD, CONTENT_KIND_POOR_CONTENT}:
            updated = self.article_repository.update_clean_result(
                article,
                cleaned_content=None,
                content_hash=None,
                language=None,
                word_count=None,
                paragraph_count=None,
                content_kind=content_kind,
                is_probably_truncated=None,
                cti_keyword_density=None,
                usability_decision=USABILITY_REJECTED,
                clean_error="kind_detect:unsupported_content_kind",
                cleaner_provenance={"fallback_path": [], "cleaner_used": "none"},
                status="rejected",
            )
            self.ingestion_job_repository.increment_processed(job)
            return Stage2RunResult(
                article_id=updated.id,
                artifact_id=artifact.id,
                job_id=job.id,
                status=updated.status,
                usability_decision=updated.usability_decision,
                dispatched_to_stage3=False,
            )

        extraction = self.extraction_service.extract(
            content_kind=content_kind,
            raw_content=article.raw_content or artifact.raw_content,
            summary=artifact.summary,
        )
        normalized = self.normalization_service.normalize(extraction.text or "")
        normalized = self.source_specific_cleaning_service.apply(source_name=artifact.source_name, content=normalized)

        if not normalized:
            updated = self.article_repository.update_clean_result(
                article,
                cleaned_content=None,
                content_hash=None,
                language=None,
                word_count=0,
                paragraph_count=0,
                content_kind=content_kind,
                is_probably_truncated=True,
                cti_keyword_density=0.0,
                usability_decision=USABILITY_REJECTED,
                clean_error="extract_primary:empty_after_clean",
                cleaner_provenance={"fallback_path": extraction.fallback_path, "cleaner_used": extraction.cleaner_used},
                status="rejected",
            )
            self.ingestion_job_repository.increment_processed(job)
            return Stage2RunResult(
                article_id=updated.id,
                artifact_id=artifact.id,
                job_id=job.id,
                status=updated.status,
                usability_decision=updated.usability_decision,
                dispatched_to_stage3=False,
            )

        language = self.language_detection_service.detect(normalized)
        if not self.language_detection_service.is_supported(language):
            quality = self.quality_service.compute(normalized)
            updated = self.article_repository.update_clean_result(
                article,
                cleaned_content=normalized,
                content_hash=None,
                language=language,
                word_count=quality.word_count,
                paragraph_count=quality.paragraph_count,
                content_kind=content_kind,
                is_probably_truncated=quality.is_probably_truncated,
                cti_keyword_density=quality.cti_keyword_density,
                usability_decision=USABILITY_REJECTED,
                clean_error="lang_gate:non_english",
                cleaner_provenance={"fallback_path": extraction.fallback_path, "cleaner_used": extraction.cleaner_used},
                status="rejected",
            )
            self.ingestion_job_repository.increment_processed(job)
            return Stage2RunResult(
                article_id=updated.id,
                artifact_id=artifact.id,
                job_id=job.id,
                status=updated.status,
                usability_decision=updated.usability_decision,
                dispatched_to_stage3=False,
            )

        quality = self.quality_service.compute(normalized)
        decision = self.quality_service.decide_usability(quality, content_kind=content_kind)
        content_hash = self.content_hash_service.compute(normalized)
        duplicate = self.article_repository.get_article_by_content_hash(content_hash)
        if duplicate is not None and duplicate.id != article.id:
            updated = self.article_repository.update_clean_result(
                article,
                cleaned_content=normalized,
                content_hash=None,
                language=language,
                word_count=quality.word_count,
                paragraph_count=quality.paragraph_count,
                content_kind=content_kind,
                is_probably_truncated=quality.is_probably_truncated,
                cti_keyword_density=quality.cti_keyword_density,
                usability_decision=USABILITY_REJECTED,
                clean_error="dedup:duplicate_content_hash",
                cleaner_provenance={"fallback_path": extraction.fallback_path, "cleaner_used": extraction.cleaner_used},
                status="rejected",
            )
            self.ingestion_job_repository.increment_processed(job)
            return Stage2RunResult(
                article_id=updated.id,
                artifact_id=artifact.id,
                job_id=job.id,
                status=updated.status,
                usability_decision=updated.usability_decision,
                dispatched_to_stage3=False,
            )

        status = "cleaned" if decision in {USABILITY_USABLE, USABILITY_DEGRADED} else "rejected"
        clean_error = None if status == "cleaned" else "quality_gate:rejected"

        updated = self.article_repository.update_clean_result(
            article,
            cleaned_content=normalized,
            content_hash=content_hash if status == "cleaned" else None,
            language=language,
            word_count=quality.word_count,
            paragraph_count=quality.paragraph_count,
            content_kind=content_kind,
            is_probably_truncated=quality.is_probably_truncated,
            cti_keyword_density=quality.cti_keyword_density,
            usability_decision=decision,
            clean_error=clean_error,
            cleaner_provenance={"fallback_path": extraction.fallback_path, "cleaner_used": extraction.cleaner_used},
            status=status,
        )

        self.ingestion_job_repository.increment_processed(job)
        dispatched = False
        if status == "cleaned" and decision in {USABILITY_USABLE, USABILITY_DEGRADED}:
            self.article_pipeline_service.dispatch_stage3_extract(
                article_id=updated.id,
                source_id=updated.source_id,
                artifact_id=artifact.id,
                canonical_url=updated.canonical_url,
                content_hash=content_hash,
                language=language,
                word_count=quality.word_count,
                paragraph_count=quality.paragraph_count,
                is_probably_truncated=quality.is_probably_truncated,
                usability_decision=decision,
                cleaned_content=normalized,
                content_kind=content_kind,
                cleaner_provenance=updated.cleaner_provenance,
            )
            dispatched = True

        return Stage2RunResult(
            article_id=updated.id,
            artifact_id=artifact.id,
            job_id=job.id,
            status=updated.status,
            usability_decision=updated.usability_decision,
            dispatched_to_stage3=dispatched,
        )
