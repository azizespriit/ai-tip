"""Shared data-transfer objects for CTI pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(slots=True, frozen=True)
class ProvenanceRecord:
    """Audit trail entry for a pipeline decision."""

    stage: str
    service: str
    decision: str
    reason: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    metadata: dict = field(default_factory=dict)
