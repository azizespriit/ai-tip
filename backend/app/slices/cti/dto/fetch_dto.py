"""Stage-1 fetch data-transfer objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from app.slices.cti.enums import ContentKind, FetchDecision, FetchStatus, RejectionReason


@dataclass(slots=True)
class RawArtifactCandidate:
    """Standardised fetch result for a single item from any source type."""

    source_item_id: str | None
    raw_url: str | None
    canonical_url: str | None
    title: str | None
    summary: str | None
    raw_content: str | None
    raw_payload: dict | None
    content_type: str | None
    http_status: int | None
    content_kind: ContentKind | None = None
    raw_fingerprint: str | None = None
    fetched_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    fetch_status: FetchStatus = FetchStatus.SUCCESS
    fetch_decision: FetchDecision = FetchDecision.PROCESS
    rejection_reason: RejectionReason | None = None
    error_message: str | None = None
    dispatch_to_stage2: bool = False
    published_at: datetime | None = None


@dataclass(slots=True, frozen=True)
class FetchDecisionResult:
    """Output of the FetchDecisionService."""

    decision: FetchDecision
    reason: str
    rejection_reason: RejectionReason | None = None


@dataclass(slots=True, frozen=True)
class PageFetchResult:
    """Structured result from ArticlePageFetchService."""

    success: bool
    raw_content: str | None = None
    raw_url: str | None = None
    content_type: str | None = None
    http_status: int | None = None
    rejection_reason: RejectionReason | None = None
    detector: str | None = None
    matched_patterns: list[str] = field(default_factory=list)
    retry_after_seconds: int | None = None


@dataclass(slots=True, frozen=True)
class Stage2DispatchPayload:
    """Typed contract Stage 1 → Stage 2."""

    article_id: UUID
    artifact_id: UUID
    source_id: UUID
    canonical_url: str
    content_kind: ContentKind
    fetched_at: datetime
