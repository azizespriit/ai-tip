"""Dedup decision helpers for Stage-1."""

from __future__ import annotations

from dataclasses import dataclass

from app.slices.cti.services.shared.idempotency_service import IdempotencyService


@dataclass(slots=True)
class DedupDecision:
    is_duplicate: bool
    reason: str | None = None


class DeduplicationService:
    def __init__(self, idempotency: IdempotencyService) -> None:
        self.idempotency = idempotency

    def precheck(
        self,
        *,
        source_id,
        source_item_id: str | None,
        canonical_url: str | None,
    ) -> DedupDecision:
        if self.idempotency.seen_source_item(source_id=source_id, source_item_id=source_item_id):
            return DedupDecision(is_duplicate=True, reason="duplicate_source_item")
        if canonical_url and self.idempotency.seen_canonical_url(canonical_url):
            return DedupDecision(is_duplicate=True, reason="duplicate_canonical_url")
        return DedupDecision(is_duplicate=False)
