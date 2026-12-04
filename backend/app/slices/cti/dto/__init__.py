"""Typed data-transfer objects for CTI pipeline stages."""

from app.slices.cti.dto.fetch_dto import (
    FetchDecisionResult,
    PageFetchResult,
    RawArtifactCandidate,
    Stage2DispatchPayload,
)
from app.slices.cti.dto.clean_dto import (
    CleanResult,
    ExtractionCandidate,
    ExtractionResult,
    LanguageResult,
    QualitySignals,
    Stage3DispatchPayload,
)
from app.slices.cti.dto.extract_dto import (
    AttackMappingRecord,
    ClassificationRecord,
    EntityRecord,
    IocRecord,
    Stage3ExtractResult,
    Stage4DispatchPayload,
)
from app.slices.cti.dto.shared_dto import ProvenanceRecord

__all__ = [
    "AttackMappingRecord",
    "ClassificationRecord",
    "CleanResult",
    "EntityRecord",
    "ExtractionCandidate",
    "ExtractionResult",
    "FetchDecisionResult",
    "IocRecord",
    "LanguageResult",
    "PageFetchResult",
    "ProvenanceRecord",
    "QualitySignals",
    "RawArtifactCandidate",
    "Stage2DispatchPayload",
    "Stage3DispatchPayload",
    "Stage3ExtractResult",
    "Stage4DispatchPayload",
]
