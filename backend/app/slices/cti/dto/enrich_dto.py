"""Stage-4 enrich data-transfer objects."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from app.slices.cti.enums import Stage4Decision


# ---------------------------------------------------------------------------
# Enrichment provenance — typed replacement for raw dicts
# ---------------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class EnrichmentProvenance:
    """Provenance record for a single enrichment source (NVD / EPSS / KEV)."""

    source: str
    status: str
    fetched_at: str
    error: str | None = None
    confidence: float | None = None
    used_cache: bool = False
    source_mode: str | None = None
    snapshot_fetched_at: str | None = None

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}

    def is_degraded_or_error(self) -> bool:
        return self.status.startswith("degraded") or self.status in {"error", "not_found"}


# ---------------------------------------------------------------------------
# Per-CVE result
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class PerCveResult:
    """Outcome of enriching a single CVE."""

    cve_id: str
    status: str  # "ok", "partial", "error"
    error_message: str | None = None
    persisted_cve: object | None = None  # Cve model row after upsert
    is_degraded: bool = False


# ---------------------------------------------------------------------------
# Stage 4 process result — replaces untyped dict from _process()
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class Stage4ProcessResult:
    """Typed return from the internal _process() method."""

    decision: Stage4Decision
    cve_count: int
    cve_results: list[PerCveResult] = field(default_factory=list)
    dispatched_to_stage5: bool = False
    partial: bool = False
    skip_reason: str | None = None


# ---------------------------------------------------------------------------
# Stage 4 → Stage 5 dispatch contract
# ---------------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class Stage5DispatchPayload:
    """Typed contract Stage 4 → Stage 5."""

    article_id: str
    source_id: str
    canonical_url: str
    content_hash: str | None
    language: str | None
    word_count: int | None
    paragraph_count: int | None
    enrich_job_id: str
    processed_at: str
    enrichment_status: str  # "full" or "partial"
    cves: list[dict] = field(default_factory=list)
    correlation_summary: dict = field(default_factory=dict)
    iocs: list[dict] = field(default_factory=list)
    entities: list[dict] = field(default_factory=list)
    tags: list[dict] = field(default_factory=list)
    attack_techniques: list[dict] = field(default_factory=list)
    extract_job_id: str | None = None
    cleaner_provenance: dict = field(default_factory=dict)
