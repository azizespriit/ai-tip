"""Stage-3 extract data-transfer objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from app.slices.cti.enums import (
    AttackMappingMethod,
    ClassificationFamily,
    EntityStatus,
    EntityType,
    IocType,
    Stage3Decision,
)


# ---------------------------------------------------------------------------
# IOC
# ---------------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class IocRecord:
    """Typed output for a single validated IOC."""

    ioc_type: IocType
    raw_value: str
    normalized_value: str
    context: str | None
    confidence: float | None
    extraction_method: str
    is_valid: bool
    is_whitelisted: bool
    whitelist_reason: str | None
    span_start: int | None = None
    span_end: int | None = None


# ---------------------------------------------------------------------------
# Entity
# ---------------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class EntityRecord:
    """Typed output for a single extracted threat entity."""

    entity_type: EntityType
    value: str
    normalized_value: str
    confidence: float
    extraction_model: str
    status: EntityStatus
    evidence_text: str | None = None
    span_start: int | None = None
    span_end: int | None = None


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class ClassificationRecord:
    """Typed output for a single article classification tag."""

    label: str
    score: float
    taxonomy_family: ClassificationFamily
    classification_model: str
    rank: int


# ---------------------------------------------------------------------------
# ATT&CK mapping
# ---------------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class AttackMappingRecord:
    """Typed output for a single ATT&CK technique mapping."""

    technique_id: str
    technique_name: str
    mapping_method: AttackMappingMethod
    confidence: float
    matched_keyword: str | None = None
    evidence_snippets: list[str] = field(default_factory=list)
    supporting_span_count: int = 0
    source_model: str | None = None
    attack_version: str | None = None


# ---------------------------------------------------------------------------
# Stage-3 aggregate result
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class Stage3ExtractResult:
    """Full output of Stage-3 extraction for a single article."""

    article_id: UUID
    source_id: UUID
    job_id: UUID
    decision: Stage3Decision
    iocs: list[IocRecord] = field(default_factory=list)
    entities: list[EntityRecord] = field(default_factory=list)
    classifications: list[ClassificationRecord] = field(default_factory=list)
    attack_mappings: list[AttackMappingRecord] = field(default_factory=list)
    cve_candidates: list[str] = field(default_factory=list)
    skip_reason: str | None = None
    error_message: str | None = None


# ---------------------------------------------------------------------------
# Stage 3 → Stage 4 dispatch contract
# ---------------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class Stage4DispatchPayload:
    """Typed contract Stage 3 → Stage 4."""

    article_id: UUID
    source_id: UUID
    canonical_url: str
    content_hash: str | None
    language: str | None
    word_count: int | None
    paragraph_count: int | None
    extract_job_id: UUID
    processed_at: str
    iocs: list[dict] = field(default_factory=list)
    entities: list[dict] = field(default_factory=list)
    tags: list[dict] = field(default_factory=list)
    attack_techniques: list[dict] = field(default_factory=list)
    cve_candidates: list[str] = field(default_factory=list)
    cleaner_provenance: dict = field(default_factory=dict)
