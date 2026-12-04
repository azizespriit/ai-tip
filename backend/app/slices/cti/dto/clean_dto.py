"""Stage-2 clean data-transfer objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from app.slices.cti.enums import (
    CleanRejectionReason,
    ContentKind,
    DegradationReason,
    ExtractionMethod,
    UsabilityDecision,
)


@dataclass(slots=True, frozen=True)
class ExtractionCandidate:
    """Result from a single extraction method."""

    method: ExtractionMethod
    text: str
    word_count: int
    paragraph_count: int
    score: float


@dataclass(slots=True, frozen=True)
class ExtractionResult:
    """Outcome of multi-extractor comparison."""

    selected: ExtractionCandidate
    candidates: list[ExtractionCandidate]
    fallback_path: list[str]
    content_kind: ContentKind


@dataclass(slots=True, frozen=True)
class LanguageResult:
    """Language detection output with confidence."""

    language: str
    confidence: float


@dataclass(slots=True, frozen=True)
class QualitySignals:
    """Weighted quality sub-signals for Stage-2."""

    word_count: int
    paragraph_count: int
    is_truncated: bool
    truncation_signals: list[str]
    boilerplate_ratio: float
    boilerplate_markers_found: list[str]
    cti_keyword_density: float
    word_count_score: float
    paragraph_score: float
    cti_density_score: float
    truncation_penalty: float
    boilerplate_penalty: float
    composite_score: float


@dataclass(slots=True)
class CleanResult:
    """Full Stage-2 output for a single article."""

    article_id: UUID
    artifact_id: UUID
    status: str
    cleaned_content: str | None
    canonical_title: str | None
    canonical_summary: str | None
    canonical_analysis_text: str | None
    content_hash: str | None
    content_kind: ContentKind | None
    extraction_method: ExtractionMethod | None
    language: str | None
    language_confidence: float | None
    quality_signals: QualitySignals | None
    usability_decision: UsabilityDecision | None
    degradation_reasons: list[DegradationReason] = field(default_factory=list)
    rejection_reason: CleanRejectionReason | None = None
    cleaner_provenance: dict | None = None


@dataclass(slots=True, frozen=True)
class Stage3DispatchPayload:
    """Typed contract Stage 2 → Stage 3."""

    article_id: UUID
    source_id: UUID
    artifact_id: UUID
    canonical_url: str
    content_hash: str
    language: str
    language_confidence: float
    word_count: int
    paragraph_count: int
    is_probably_truncated: bool
    usability_decision: str
    cleaned_content: str
    content_kind: str
    extraction_method: str
    quality_composite_score: float
    cleaner_provenance: dict
