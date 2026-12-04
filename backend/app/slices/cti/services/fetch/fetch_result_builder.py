"""Stage-1 fetch artifact contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(slots=True)
class RawArtifactCandidate:
    source_item_id: str | None
    raw_url: str | None
    canonical_url: str | None
    title: str | None
    summary: str | None
    raw_content: str | None
    raw_payload: dict | None
    content_type: str | None
    http_status: int | None
    fetched_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    fetch_status: str = "success"
    rejection_reason: str | None = None
    error_message: str | None = None
    dispatch_to_stage2: bool = False
    published_at: datetime | None = None
