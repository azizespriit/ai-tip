"""Stage-2 clean orchestrator — replaces the monolithic pipeline service."""

from __future__ import annotations

from uuid import UUID

import structlog

from app.slices.cti.dto.clean_dto import CleanResult, Stage3DispatchPayload
from app.slices.cti.enums import (
    CleanRejectionReason,
    ContentKind,
    JobEventKind,
    UsabilityDecision,
)
from app.slices.cti.models import CtiArticle, CtiRawArtifact, IngestionJob
from app.slices.cti.repositories import (
    ArticleRepository,
    IngestionJobEventRepository,
    IngestionJobRepository,
    RawArtifactRepository,
)
from app.slices.cti.services.clean.canonical_text_service import CanonicalTextService
from app.slices.cti.services.clean.clean_decision_service import CleanDecisionService
from app.slices.cti.services.clean.content_hash_service import ContentHashService
from app.slices.cti.services.clean.extractor_orchestrator_service import ExtractorOrchestratorService
from app.slices.cti.services.clean.language_detection_service import LanguageDetectionService
from app.slices.cti.services.clean.quality_scoring_service import QualityScoringService
from app.slices.cti.services.clean.source_specific_cleaning_service import SourceSpecificCleaningService
from app.slices.cti.services.clean.text_normalization_service import TextNormalizationService
from app.slices.cti.services.fetch.content_classifier_service import ContentClassifierService
from app.slices.cti.services.orchestration.article_pipeline_service import ArticlePipelineService

logger = structlog.get_logger(__name__)

_TERMINAL_STATUSES = frozenset({"cleaned", "extracted", "enriched", "embedded", "rejected"})


class Stage2CleanOrchestrator:
    def __init__(
        self,
        *,
        article_repository: ArticleRepository,
        raw_artifact_repository: RawArtifactRepository,
        ingestion_job_repository: IngestionJobRepository,
        job_event_repository: IngestionJobEventRepository,
        content_classifier: ContentClassifierService,
        extractor: ExtractorOrchestratorService,
        normalization_service: TextNormalizationService,
        source_specific_cleaning: SourceSpecificCleaningService,
        language_detection: LanguageDetectionService,
        quality_scoring: QualityScoringService,
        clean_decision: CleanDecisionService,
        content_hash_service: ContentHashService,
        canonical_text_service: CanonicalTextService,
        article_pipeline_service: ArticlePipelineService,
    ) -> None:
        self.article_repository = article_repository
        self.raw_artifact_repository = raw_artifact_repository
        self.ingestion_job_repository = ingestion_job_repository
        self.job_event_repository = job_event_repository
        self.content_classifier = content_classifier
        self.extractor = extractor
        self.normalization_service = normalization_service
        self.source_specific_cleaning = source_specific_cleaning
        self.language_detection = language_detection
        self.quality_scoring = quality_scoring
        self.clean_decision = clean_decision
        self.content_hash_service = content_hash_service
        self.canonical_text_service = canonical_text_service
        self.article_pipeline_service = article_pipeline_service

    # ── Public API ──────────────────────────────────────────────

    def run(self, *, article_id: UUID, artifact_id: UUID, source_id: UUID) -> CleanResult:
        job = self.ingestion_job_repository.create_clean_job(source_id=source_id)
        self.ingestion_job_repository.increment_fetched(job)

        article = self.article_repository.get_article_by_id(article_id)
        artifact = self.raw_artifact_repository.get_by_id(artifact_id)
        if article is None or artifact is None:
            self.ingestion_job_repository.increment_failed(job)
            self.ingestion_job_repository.fail_job(job, error_message="stage2:persist:not_found")
            raise ValueError("stage2:persist:not_found")

        try:
            result = self._process(article=article, artifact=artifact, job=job)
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
            )
            try:
                self.article_repository.mark_clean_failed(
                    article, clean_error=f"stage2:failed:{type(exc).__name__}",
                )
            except Exception:  # noqa: BLE001
                logger.exception("cti_stage2_mark_failed_error", article_id=str(article_id))
            raise

    # ── Core pipeline ───────────────────────────────────────────

    def _process(self, *, article: CtiArticle, artifact: CtiRawArtifact, job: IngestionJob) -> CleanResult:
        # 1. Idempotency: already processed
        if article.status in _TERMINAL_STATUSES and article.cleaned_content:
            self.ingestion_job_repository.increment_processed(job)
            return self._existing_result(article, artifact)

        # 2. Canonical-URL dedup
        canonical_match = self.article_repository.get_article_by_canonical_url(article.canonical_url)
        if canonical_match is not None and canonical_match.id != article.id:
            return self._reject(
                article=article, artifact=artifact, job=job,
                reason=CleanRejectionReason.DUPLICATE_CANONICAL_URL,
            )

        # 3. Content classification
        content_kind = self.content_classifier.classify(
            raw_content=article.raw_content or artifact.raw_content,
            summary=artifact.summary,
            raw_payload=artifact.raw_payload,
            content_type=artifact.content_type,
        )

        if content_kind in {ContentKind.STRUCTURED_API_PAYLOAD, ContentKind.POOR_CONTENT}:
            return self._reject(
                article=article, artifact=artifact, job=job,
                reason=CleanRejectionReason.UNSUPPORTED_CONTENT_KIND,
                content_kind=content_kind,
            )

        # 4. Extraction
        extraction = self.extractor.extract(
            content_kind=content_kind,
            raw_content=article.raw_content or artifact.raw_content,
            summary=artifact.summary,
        )

        # 5. Normalization
        normalized = self.normalization_service.normalize(extraction.selected.text or "")
        normalized = self.source_specific_cleaning.apply(source_name=artifact.source_name, content=normalized)

        if not normalized:
            return self._reject(
                article=article, artifact=artifact, job=job,
                reason=CleanRejectionReason.EMPTY_AFTER_EXTRACTION,
                content_kind=content_kind,
                provenance={"fallback_path": extraction.fallback_path, "method": extraction.selected.method},
            )

        # 6. Language gate
        lang_result = self.language_detection.detect(normalized)
        if not self.language_detection.is_supported(lang_result):
            quality = self.quality_scoring.compute(normalized)
            return self._reject(
                article=article, artifact=artifact, job=job,
                reason=CleanRejectionReason.LANGUAGE_REJECTED,
                content_kind=content_kind,
                cleaned_content=normalized,
                language=lang_result.language,
                language_confidence=lang_result.confidence,
                quality=quality,
                provenance={"fallback_path": extraction.fallback_path, "method": extraction.selected.method},
            )

        # 7. Quality scoring
        quality = self.quality_scoring.compute(normalized)
        decision, degradation_reasons = self.clean_decision.decide(
            quality=quality, language=lang_result, content_kind=content_kind,
        )

        # 8. Content-hash dedup
        content_hash = self.content_hash_service.compute(normalized)
        duplicate = self.article_repository.get_article_by_content_hash(content_hash)
        if duplicate is not None and duplicate.id != article.id:
            return self._reject(
                article=article, artifact=artifact, job=job,
                reason=CleanRejectionReason.DUPLICATE_CONTENT_HASH,
                content_kind=content_kind,
                cleaned_content=normalized,
                language=lang_result.language,
                language_confidence=lang_result.confidence,
                quality=quality,
                provenance={"fallback_path": extraction.fallback_path, "method": extraction.selected.method},
            )

        # 9. Quality gate
        if decision == UsabilityDecision.REJECTED:
            return self._reject(
                article=article, artifact=artifact, job=job,
                reason=CleanRejectionReason.QUALITY_GATE_FAILED,
                content_kind=content_kind,
                cleaned_content=normalized,
                language=lang_result.language,
                language_confidence=lang_result.confidence,
                quality=quality,
                provenance={"fallback_path": extraction.fallback_path, "method": extraction.selected.method},
            )

        # 10. Canonical text derivation
        canonical_title = self.canonical_text_service.derive_title(normalized, artifact.title)
        canonical_summary = self.canonical_text_service.derive_summary(normalized, artifact.summary)
        canonical_analysis = self.canonical_text_service.derive_analysis_text(normalized)

        # 11. Persist + dispatch
        provenance = {
            "fallback_path": extraction.fallback_path,
            "method": extraction.selected.method,
            "candidates": len(extraction.candidates),
        }

        updated = self.article_repository.update_clean_result(
            article,
            cleaned_content=normalized,
            content_hash=content_hash,
            language=lang_result.language,
            language_confidence=lang_result.confidence,
            word_count=quality.word_count,
            paragraph_count=quality.paragraph_count,
            content_kind=content_kind,
            is_probably_truncated=quality.is_truncated,
            cti_keyword_density=quality.cti_keyword_density,
            quality_composite_score=quality.composite_score,
            usability_decision=decision,
            clean_error=None,
            rejection_reason=None,
            degradation_reasons=[r.value for r in degradation_reasons] if degradation_reasons else None,
            extraction_method=extraction.selected.method,
            cleaner_provenance=provenance,
            status="cleaned",
        )

        self.ingestion_job_repository.increment_processed(job)

        self.job_event_repository.create_event(
            job_id=job.id,
            article_id=article.id,
            artifact_id=artifact.id,
            event_kind=JobEventKind.ITEM_CLEANED,
            stage="stage2",
            decision=decision,
            reason="cleaned_and_dispatching",
            metadata={
                "extraction_method": extraction.selected.method,
                "quality_composite": quality.composite_score,
                "degradation_reasons": [r.value for r in degradation_reasons],
            },
        )

        payload = Stage3DispatchPayload(
            article_id=updated.id,
            source_id=updated.source_id,
            artifact_id=artifact.id,
            canonical_url=updated.canonical_url,
            content_hash=content_hash,
            language=lang_result.language,
            language_confidence=lang_result.confidence,
            word_count=quality.word_count,
            paragraph_count=quality.paragraph_count,
            is_probably_truncated=quality.is_truncated,
            usability_decision=decision,
            cleaned_content=normalized,
            content_kind=content_kind,
            extraction_method=extraction.selected.method,
            quality_composite_score=quality.composite_score,
            cleaner_provenance=provenance,
        )

        self.article_pipeline_service.dispatch_stage3_extract(
            article_id=payload.article_id,
            source_id=payload.source_id,
            artifact_id=payload.artifact_id,
            canonical_url=payload.canonical_url,
            content_hash=payload.content_hash,
            language=payload.language,
            word_count=payload.word_count,
            paragraph_count=payload.paragraph_count,
            is_probably_truncated=payload.is_probably_truncated,
            usability_decision=payload.usability_decision,
            cleaned_content=payload.cleaned_content,
            content_kind=payload.content_kind,
            cleaner_provenance=provenance,
        )

        return CleanResult(
            article_id=updated.id,
            artifact_id=artifact.id,
            status="cleaned",
            cleaned_content=normalized,
            canonical_title=canonical_title,
            canonical_summary=canonical_summary,
            canonical_analysis_text=canonical_analysis,
            content_hash=content_hash,
            content_kind=content_kind,
            extraction_method=extraction.selected.method,
            language=lang_result.language,
            language_confidence=lang_result.confidence,
            quality_signals=quality,
            usability_decision=decision,
            degradation_reasons=degradation_reasons,
            cleaner_provenance=provenance,
        )

    # ── Helpers ─────────────────────────────────────────────────

    def _reject(
        self,
        *,
        article: CtiArticle,
        artifact: CtiRawArtifact,
        job: IngestionJob,
        reason: CleanRejectionReason,
        content_kind: ContentKind | None = None,
        cleaned_content: str | None = None,
        language: str | None = None,
        language_confidence: float | None = None,
        quality=None,
        provenance: dict | None = None,
    ) -> CleanResult:
        self.article_repository.update_clean_result(
            article,
            cleaned_content=cleaned_content,
            content_hash=None,
            language=language,
            language_confidence=language_confidence,
            word_count=quality.word_count if quality else None,
            paragraph_count=quality.paragraph_count if quality else None,
            content_kind=content_kind,
            is_probably_truncated=quality.is_truncated if quality else None,
            cti_keyword_density=quality.cti_keyword_density if quality else None,
            quality_composite_score=quality.composite_score if quality else None,
            usability_decision=UsabilityDecision.REJECTED,
            clean_error=reason,
            rejection_reason=str(reason),
            cleaner_provenance=provenance or {"fallback_path": [], "method": "none"},
            status="rejected",
        )

        self.ingestion_job_repository.increment_processed(job)

        # Build quality-breakdown metadata for observability (Remediation 4)
        event_metadata: dict | None = None
        if quality is not None:
            event_metadata = {
                "composite_score": round(quality.composite_score, 4),
                "word_count": quality.word_count,
                "word_count_score": round(quality.word_count_score, 4),
                "paragraph_count": quality.paragraph_count,
                "paragraph_score": round(quality.paragraph_score, 4),
                "cti_keyword_density": round(quality.cti_keyword_density, 5),
                "cti_density_score": round(quality.cti_density_score, 4),
                "truncation_penalty": round(quality.truncation_penalty, 4),
                "boilerplate_penalty": round(quality.boilerplate_penalty, 4),
                "boilerplate_ratio": round(quality.boilerplate_ratio, 4),
                "is_truncated": quality.is_truncated,
            }

        self.job_event_repository.create_event(
            job_id=job.id,
            article_id=article.id,
            artifact_id=artifact.id,
            event_kind=JobEventKind.ITEM_REJECTED,
            stage="stage2",
            decision=UsabilityDecision.REJECTED,
            reason=reason,
            metadata=event_metadata,
        )

        logger.info(
            "cti_stage2_rejected",
            article_id=str(article.id),
            reason=str(reason),
            word_count=quality.word_count if quality else None,
            composite_score=round(quality.composite_score, 4) if quality else None,
            word_score=round(quality.word_count_score, 4) if quality else None,
            cti_density=round(quality.cti_keyword_density, 5) if quality else None,
            cti_density_score=round(quality.cti_density_score, 4) if quality else None,
            truncation_penalty=round(quality.truncation_penalty, 4) if quality else None,
            boilerplate_penalty=round(quality.boilerplate_penalty, 4) if quality else None,
        )

        return CleanResult(
            article_id=article.id,
            artifact_id=artifact.id,
            status="rejected",
            cleaned_content=cleaned_content,
            canonical_title=None,
            canonical_summary=None,
            canonical_analysis_text=None,
            content_hash=None,
            content_kind=content_kind,
            extraction_method=None,
            language=language,
            language_confidence=language_confidence,
            quality_signals=quality,
            usability_decision=UsabilityDecision.REJECTED,
            rejection_reason=reason,
            cleaner_provenance=provenance,
        )

    def _existing_result(self, article: CtiArticle, artifact: CtiRawArtifact) -> CleanResult:
        return CleanResult(
            article_id=article.id,
            artifact_id=artifact.id,
            status=article.status,
            cleaned_content=article.cleaned_content,
            canonical_title=getattr(article, "canonical_title", None),
            canonical_summary=getattr(article, "canonical_summary", None),
            canonical_analysis_text=getattr(article, "canonical_analysis_text", None),
            content_hash=article.content_hash,
            content_kind=article.content_kind,
            extraction_method=getattr(article, "extraction_method", None),
            language=article.language,
            language_confidence=getattr(article, "language_confidence", None),
            quality_signals=None,
            usability_decision=article.usability_decision,
            cleaner_provenance=article.cleaner_provenance,
        )
