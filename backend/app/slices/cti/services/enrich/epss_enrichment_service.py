"""EPSS enrichment service with persisted fallback cache."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlencode, urlsplit, urlunsplit

from app.core.config import settings
from app.slices.cti.clients import EpssClient
from app.slices.cti.dto.enrich_dto import EnrichmentProvenance
from app.slices.cti.models import Cve
from app.slices.cti.repositories import SourceRepository
from app.slices.cti.services.enrich.enrichment_cache_service import EnrichmentCacheService
from app.slices.cti.services.orchestration.retry_policy_service import run_with_retry


@dataclass(slots=True)
class EpssEnrichmentResult:
    epss_score: float | None
    epss_percentile: float | None
    provenance: EnrichmentProvenance


class EpssEnrichmentService:
    def __init__(
        self,
        *,
        epss_client: EpssClient,
        source_repository: SourceRepository,
        cache_service: EnrichmentCacheService,
    ) -> None:
        self.epss_client = epss_client
        self.source_repository = source_repository
        self.cache_service = cache_service

    def enrich(self, *, cve_id: str, existing_cve: Cve | None) -> EpssEnrichmentResult:
        now = datetime.now(UTC).isoformat()
        fallback_score, fallback_percentile = self.cache_service.get_epss_fallback(existing_cve=existing_cve)

        epss_source = self.source_repository.get_first_active_api_source(api_subtype="epss")
        epss_url = (epss_source.url if epss_source is not None else (settings.epss_api_url or "")).strip()
        source_mode = "db_source" if epss_source is not None else "env_default"

        if not epss_url:
            return EpssEnrichmentResult(
                epss_score=fallback_score,
                epss_percentile=fallback_percentile,
                provenance=EnrichmentProvenance(
                    source="epss",
                    status="degraded_no_source",
                    fetched_at=now,
                    error="epss_source_missing",
                    confidence=fallback_score,
                    used_cache=True,
                    source_mode=source_mode,
                ),
            )

        url = self._build_query_url(epss_url, cve_id)

        try:
            _, payload = run_with_retry(lambda: self.epss_client.fetch(url))
        except Exception as exc:  # noqa: BLE001
            return EpssEnrichmentResult(
                epss_score=fallback_score,
                epss_percentile=fallback_percentile,
                provenance=EnrichmentProvenance(
                    source="epss",
                    status="degraded_api_unavailable",
                    fetched_at=now,
                    error=str(exc),
                    confidence=fallback_score,
                    used_cache=True,
                    source_mode=source_mode,
                ),
            )

        data = payload.get("data", []) if isinstance(payload, dict) else []
        row = self._pick_cve_row(data=data, cve_id=cve_id)
        if row is None:
            return EpssEnrichmentResult(
                epss_score=fallback_score,
                epss_percentile=fallback_percentile,
                provenance=EnrichmentProvenance(
                    source="epss",
                    status="not_found",
                    fetched_at=now,
                    confidence=fallback_score,
                    used_cache=fallback_score is not None,
                    source_mode=source_mode,
                ),
            )

        score = self._to_float(row.get("epss"))
        percentile = self._to_float(row.get("percentile"))
        return EpssEnrichmentResult(
            epss_score=score,
            epss_percentile=percentile,
            provenance=EnrichmentProvenance(
                source="epss",
                status="ok",
                fetched_at=now,
                confidence=score,
                source_mode=source_mode,
            ),
        )

    def _pick_cve_row(self, *, data: list[dict], cve_id: str) -> dict | None:
        for item in data or []:
            if str((item or {}).get("cve", "")).upper() == cve_id.upper():
                return item
        return None

    def _to_float(self, value) -> float | None:
        try:
            if value is None:
                return None
            return float(value)
        except Exception:  # noqa: BLE001
            return None

    def _build_query_url(self, base_url: str, cve_id: str) -> str:
        parts = urlsplit(base_url)
        if not parts.query:
            query = urlencode({"cve": cve_id})
            return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))

        separator = "&" if parts.query else ""
        query = f"{parts.query}{separator}{urlencode({'cve': cve_id})}"
        return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))
