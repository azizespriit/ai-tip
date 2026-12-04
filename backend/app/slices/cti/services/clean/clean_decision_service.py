"""Usability + degradation decision service for Stage-2."""

from __future__ import annotations

from app.core.config import settings
from app.slices.cti.dto.clean_dto import LanguageResult, QualitySignals
from app.slices.cti.enums import ContentKind, DegradationReason, UsabilityDecision


class CleanDecisionService:
    """Single point of truth for Stage-2 usability decisions."""

    def decide(
        self,
        *,
        quality: QualitySignals,
        language: LanguageResult,
        content_kind: ContentKind | None,
    ) -> tuple[UsabilityDecision, list[DegradationReason]]:
        reasons: list[DegradationReason] = []

        # Collect degradation signals
        if quality.word_count < settings.cti_quality_min_usable_words:
            reasons.append(DegradationReason.LOW_WORD_COUNT)

        if quality.paragraph_count < settings.cti_quality_min_usable_paragraphs:
            reasons.append(DegradationReason.LOW_PARAGRAPH_COUNT)

        if quality.is_truncated:
            reasons.append(DegradationReason.TRUNCATED)

        if quality.boilerplate_ratio >= 0.2:
            reasons.append(DegradationReason.HIGH_BOILERPLATE)

        if quality.cti_keyword_density < 0.005:
            reasons.append(DegradationReason.LOW_CTI_DENSITY)

        if language.confidence < settings.cti_language_min_confidence:
            reasons.append(DegradationReason.LANGUAGE_LOW_CONFIDENCE)

        if content_kind == ContentKind.RSS_SUMMARY_ONLY:
            reasons.append(DegradationReason.RSS_SUMMARY_FALLBACK)

        if quality.composite_score < settings.cti_quality_usable_threshold:
            reasons.append(DegradationReason.LOW_COMPOSITE_SCORE)

        # Decision based on thresholds
        if quality.composite_score >= settings.cti_quality_usable_threshold and not reasons:
            return UsabilityDecision.USABLE, []

        if quality.composite_score >= settings.cti_quality_usable_threshold:
            return UsabilityDecision.USABLE, reasons

        # RSS summaries are inherently short — the composite formula (word_count/500)
        # structurally cannot reach 0.35 for typical RSS snippets (20-60 words).
        # Accept them as DEGRADED if they meet the RSS word-count floor regardless
        # of composite score.  Short summaries rarely contain exact CTI keywords,
        # but articles from CTI feeds are relevant by provenance.
        if content_kind == ContentKind.RSS_SUMMARY_ONLY:
            if quality.word_count >= settings.cti_quality_min_rss_degraded_words:
                return UsabilityDecision.DEGRADED, reasons

        if quality.composite_score >= settings.cti_quality_degraded_threshold:
            # RSS summaries with enough words still pass as degraded
            if content_kind == ContentKind.RSS_SUMMARY_ONLY:
                if quality.word_count >= settings.cti_quality_min_rss_degraded_words:
                    return UsabilityDecision.DEGRADED, reasons

            if quality.word_count >= settings.cti_quality_min_degraded_words:
                return UsabilityDecision.DEGRADED, reasons

        return UsabilityDecision.REJECTED, reasons
