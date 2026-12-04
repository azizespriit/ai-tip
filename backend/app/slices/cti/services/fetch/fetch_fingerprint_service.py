"""Deterministic fingerprinting for Stage-1 deduplication."""

from __future__ import annotations

import hashlib


class FetchFingerprintService:
    """Compute deterministic fingerprints for fetch items."""

    def compute_source_item_id(
        self,
        *,
        entry_id: str | None,
        link: str | None,
        title: str | None,
    ) -> str:
        raw = "|".join([entry_id or "", link or "", title or ""])
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def compute_raw_fingerprint(self, raw_content: str | None) -> str | None:
        if not raw_content or not raw_content.strip():
            return None
        return hashlib.sha256(raw_content.encode("utf-8")).hexdigest()
