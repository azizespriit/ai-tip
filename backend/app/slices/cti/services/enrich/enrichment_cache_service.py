"""Fallback cache helpers for Stage-4 enrichment."""

from __future__ import annotations

from datetime import date

from app.slices.cti.models import Cve


class EnrichmentCacheService:
    def get_epss_fallback(self, *, existing_cve: Cve | None) -> tuple[float | None, float | None]:
        if existing_cve is None:
            return None, None
        return existing_cve.epss_score, existing_cve.epss_percentile

    def get_kev_fallback(self, *, existing_cve: Cve | None) -> tuple[bool, date | None]:
        if existing_cve is None:
            return False, None
        return bool(existing_cve.in_kev), existing_cve.kev_date_added
