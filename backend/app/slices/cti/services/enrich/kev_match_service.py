"""KEV correlation service (local-first, live fallback)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from app.core.config import settings
from app.slices.cti.clients import KevClient
from app.slices.cti.dto.enrich_dto import EnrichmentProvenance
from app.slices.cti.models import Cve
from app.slices.cti.repositories import RawArtifactRepository, SourceRepository
from app.slices.cti.services.enrich.enrichment_cache_service import EnrichmentCacheService
from app.slices.cti.services.orchestration.retry_policy_service import run_with_retry


@dataclass(slots=True)
class KevMatchResult:
    in_kev: bool
    kev_date_added: date | None
    provenance: EnrichmentProvenance


class KevMatchService:
    def __init__(
        self,
        *,
        raw_artifact_repository: RawArtifactRepository,
        source_repository: SourceRepository,
        kev_client: KevClient,
        cache_service: EnrichmentCacheService,
    ) -> None:
        self.raw_artifact_repository = raw_artifact_repository
        self.source_repository = source_repository
        self.kev_client = kev_client
        self.cache_service = cache_service

    def match(self, *, cve_id: str, existing_cve: Cve | None) -> KevMatchResult:
        now = datetime.now(UTC)
        now_iso = now.isoformat()

        local = self._match_from_local_snapshot(cve_id=cve_id, now=now)
        if local is not None:
            return local

        kev_source = self.source_repository.get_first_active_api_source(api_subtype="kev")
        kev_url = (kev_source.url if kev_source is not None else (settings.cisa_kev_url or "")).strip()
        source_mode = "db_source" if kev_source is not None else "env_default"

        if not kev_url:
            fallback_in_kev, fallback_date = self.cache_service.get_kev_fallback(existing_cve=existing_cve)
            return KevMatchResult(
                in_kev=fallback_in_kev,
                kev_date_added=fallback_date,
                provenance=EnrichmentProvenance(
                    source="kev",
                    status="degraded_no_source",
                    fetched_at=now_iso,
                    error="kev_source_missing",
                    used_cache=existing_cve is not None,
                    source_mode=source_mode,
                ),
            )

        try:
            _, payload = run_with_retry(lambda: self.kev_client.fetch(kev_url))
            in_kev, date_added = self._extract_from_payload(payload=payload, cve_id=cve_id)
            return KevMatchResult(
                in_kev=in_kev,
                kev_date_added=date_added,
                provenance=EnrichmentProvenance(
                    source="kev",
                    status="ok_live",
                    fetched_at=now_iso,
                    source_mode=source_mode,
                ),
            )
        except Exception as exc:  # noqa: BLE001
            fallback_in_kev, fallback_date = self.cache_service.get_kev_fallback(existing_cve=existing_cve)
            return KevMatchResult(
                in_kev=fallback_in_kev,
                kev_date_added=fallback_date,
                provenance=EnrichmentProvenance(
                    source="kev",
                    status="degraded_live_error",
                    fetched_at=now_iso,
                    error=str(exc),
                    used_cache=existing_cve is not None,
                    source_mode=source_mode,
                ),
            )

    def _match_from_local_snapshot(self, *, cve_id: str, now: datetime) -> KevMatchResult | None:
        snapshot_at = self.raw_artifact_repository.get_latest_kev_snapshot_time()
        if snapshot_at is None:
            return None

        max_age = timedelta(minutes=max(settings.cti_kev_local_stale_minutes, 1))
        if snapshot_at.tzinfo is None:
            snapshot_at = snapshot_at.replace(tzinfo=UTC)
        is_stale = (now - snapshot_at) > max_age
        if is_stale:
            return None

        artifact = self.raw_artifact_repository.get_latest_kev_cve_artifact(cve_id=cve_id)
        if artifact is None:
            return KevMatchResult(
                in_kev=False,
                kev_date_added=None,
                provenance=EnrichmentProvenance(
                    source="kev",
                    status="ok_local_not_listed",
                    fetched_at=now.isoformat(),
                    used_cache=True,
                    snapshot_fetched_at=snapshot_at.isoformat(),
                ),
            )

        date_added = self._parse_date((artifact.raw_payload or {}).get("dateAdded"))
        return KevMatchResult(
            in_kev=True,
            kev_date_added=date_added,
            provenance=EnrichmentProvenance(
                source="kev",
                status="ok_local",
                fetched_at=now.isoformat(),
                used_cache=True,
                snapshot_fetched_at=snapshot_at.isoformat(),
            ),
        )

    def _extract_from_payload(self, *, payload: dict[str, Any], cve_id: str) -> tuple[bool, date | None]:
        vulnerabilities = payload.get("vulnerabilities", []) if isinstance(payload, dict) else []
        for item in vulnerabilities or []:
            if str((item or {}).get("cveID", "")).upper() != cve_id.upper():
                continue
            return True, self._parse_date((item or {}).get("dateAdded"))
        return False, None

    def _parse_date(self, value: str | None) -> date | None:
        if not value:
            return None
        try:
            if len(value) == 10:
                return datetime.strptime(value, "%Y-%m-%d").date()
            return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
        except Exception:  # noqa: BLE001
            return None
