"""NVD enrichment service for CVE metadata."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx

from app.slices.cti.clients import NvdClient
from app.slices.cti.dto.enrich_dto import EnrichmentProvenance
from app.slices.cti.services.orchestration.retry_policy_service import run_with_retry


@dataclass(slots=True)
class NvdEnrichmentResult:
    description: str | None
    cvss_base_score: float | None
    cvss_severity: str | None
    nvd_last_modified: datetime | None
    cpe_matches: list[dict] | None
    provenance: EnrichmentProvenance


class NvdEnrichmentService:
    def __init__(self, *, nvd_client: NvdClient) -> None:
        self.nvd_client = nvd_client

    def enrich(self, *, cve_id: str) -> NvdEnrichmentResult:
        now = datetime.now(UTC).isoformat()
        try:
            status_code, payload = run_with_retry(lambda: self.nvd_client.fetch_cve(cve_id=cve_id))
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return NvdEnrichmentResult(
                    description=None,
                    cvss_base_score=None,
                    cvss_severity=None,
                    nvd_last_modified=None,
                    cpe_matches=None,
                    provenance=EnrichmentProvenance(
                        source="nvd",
                        status="not_found",
                        fetched_at=now,
                    ),
                )
            return NvdEnrichmentResult(
                description=None,
                cvss_base_score=None,
                cvss_severity=None,
                nvd_last_modified=None,
                cpe_matches=None,
                provenance=EnrichmentProvenance(
                    source="nvd",
                    status="error",
                    fetched_at=now,
                    error=str(exc),
                ),
            )
        except Exception as exc:  # noqa: BLE001
            return NvdEnrichmentResult(
                description=None,
                cvss_base_score=None,
                cvss_severity=None,
                nvd_last_modified=None,
                cpe_matches=None,
                provenance=EnrichmentProvenance(
                    source="nvd",
                    status="error",
                    fetched_at=now,
                    error=str(exc),
                ),
            )

        vulnerabilities = payload.get("vulnerabilities", []) if isinstance(payload, dict) else []
        if status_code == 404 or not vulnerabilities:
            return NvdEnrichmentResult(
                description=None,
                cvss_base_score=None,
                cvss_severity=None,
                nvd_last_modified=None,
                cpe_matches=[],
                provenance=EnrichmentProvenance(
                    source="nvd",
                    status="not_found",
                    fetched_at=now,
                ),
            )

        cve_node = ((vulnerabilities[0] or {}).get("cve") or {}) if vulnerabilities else {}
        description = self._pick_description(cve_node.get("descriptions", []))
        cvss_base_score, cvss_severity = self._extract_cvss(cve_node.get("metrics", {}))
        nvd_last_modified = self._parse_datetime(cve_node.get("lastModified"))
        cpe_matches = self._extract_cpe_matches(cve_node.get("configurations", []))

        return NvdEnrichmentResult(
            description=description,
            cvss_base_score=cvss_base_score,
            cvss_severity=cvss_severity,
            nvd_last_modified=nvd_last_modified,
            cpe_matches=cpe_matches,
            provenance=EnrichmentProvenance(
                source="nvd",
                status="ok",
                fetched_at=now,
            ),
        )

    def _pick_description(self, descriptions: list[dict[str, Any]]) -> str | None:
        for item in descriptions or []:
            if (item or {}).get("lang") == "en":
                value = (item or {}).get("value")
                if value:
                    return str(value)
        for item in descriptions or []:
            value = (item or {}).get("value")
            if value:
                return str(value)
        return None

    def _extract_cvss(self, metrics: dict[str, Any]) -> tuple[float | None, str | None]:
        metric_keys = ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2")
        for key in metric_keys:
            entries = metrics.get(key, []) if isinstance(metrics, dict) else []
            if not entries:
                continue
            cvss_data = (entries[0] or {}).get("cvssData", {})
            base_score = cvss_data.get("baseScore")
            severity = cvss_data.get("baseSeverity")
            normalized_severity = str(severity).lower() if severity else None
            if normalized_severity not in {"low", "medium", "high", "critical"}:
                normalized_severity = None
            return (float(base_score) if base_score is not None else None, normalized_severity)
        return None, None

    def _extract_cpe_matches(self, configurations: list[dict[str, Any]]) -> list[dict]:
        matches: list[dict] = []

        def _walk_nodes(nodes: list[dict[str, Any]]) -> None:
            for node in nodes or []:
                for match in (node or {}).get("cpeMatch", []) or []:
                    criteria = (match or {}).get("criteria")
                    if not criteria:
                        continue
                    matches.append(
                        {
                            "criteria": criteria,
                            "vulnerable": bool((match or {}).get("vulnerable", False)),
                            "versionStartIncluding": (match or {}).get("versionStartIncluding"),
                            "versionStartExcluding": (match or {}).get("versionStartExcluding"),
                            "versionEndIncluding": (match or {}).get("versionEndIncluding"),
                            "versionEndExcluding": (match or {}).get("versionEndExcluding"),
                        }
                    )
                _walk_nodes((node or {}).get("children", []) or [])

        for configuration in configurations or []:
            _walk_nodes((configuration or {}).get("nodes", []) or [])

        deduped: dict[str, dict] = {}
        for match in matches:
            deduped[match["criteria"]] = match
        return list(deduped.values())

    def _parse_datetime(self, value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:  # noqa: BLE001
            return None
