"""Merge strategy for multi-source Stage-4 CVE enrichment."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from app.slices.cti.dto.enrich_dto import EnrichmentProvenance
from app.slices.cti.models import Cve
from app.slices.cti.services.enrich.epss_enrichment_service import EpssEnrichmentResult
from app.slices.cti.services.enrich.kev_match_service import KevMatchResult
from app.slices.cti.services.enrich.nvd_enrichment_service import NvdEnrichmentResult


@dataclass(slots=True)
class CveMergedPayload:
    cve_id: str
    description: str | None
    cvss_base_score: float | None
    cvss_severity: str | None
    epss_score: float | None
    epss_percentile: float | None
    in_kev: bool
    kev_date_added: date | None
    nvd_last_modified: datetime | None
    cpe_matches: list[dict] | None
    nvd_provenance: EnrichmentProvenance
    epss_provenance: EnrichmentProvenance
    kev_provenance: EnrichmentProvenance

    def to_upsert_dict(self) -> dict:
        """Convert to dict compatible with CveUpsertInput TypedDict."""
        return {
            "cve_id": self.cve_id,
            "description": self.description,
            "cvss_base_score": self.cvss_base_score,
            "cvss_severity": self.cvss_severity,
            "epss_score": self.epss_score,
            "epss_percentile": self.epss_percentile,
            "in_kev": self.in_kev,
            "kev_date_added": self.kev_date_added,
            "nvd_last_modified": self.nvd_last_modified,
            "cpe_matches": self.cpe_matches,
            "nvd_provenance": self.nvd_provenance.to_dict(),
            "epss_provenance": self.epss_provenance.to_dict(),
            "kev_provenance": self.kev_provenance.to_dict(),
        }


class CveMergeService:
    def merge(
        self,
        *,
        cve_id: str,
        existing: Cve | None,
        nvd: NvdEnrichmentResult,
        epss: EpssEnrichmentResult,
        kev: KevMatchResult,
    ) -> CveMergedPayload:
        if existing is None:
            description = None
            cvss_base_score = None
            cvss_severity = None
            epss_score = None
            epss_percentile = None
            in_kev = False
            kev_date_added = None
            nvd_last_modified = None
            cpe_matches = None
        else:
            description = existing.description
            cvss_base_score = existing.cvss_base_score
            cvss_severity = existing.cvss_severity
            epss_score = existing.epss_score
            epss_percentile = existing.epss_percentile
            in_kev = existing.in_kev
            kev_date_added = existing.kev_date_added
            nvd_last_modified = existing.nvd_last_modified
            cpe_matches = existing.cpe_matches

        if nvd.provenance.status in {"ok", "not_found"}:
            description = nvd.description
            cvss_base_score = nvd.cvss_base_score
            cvss_severity = nvd.cvss_severity
            nvd_last_modified = nvd.nvd_last_modified
            cpe_matches = nvd.cpe_matches

        # EPSS service already applies cache fallback when needed.
        epss_score = epss.epss_score
        epss_percentile = epss.epss_percentile

        # KEV service already applies cache fallback when needed.
        in_kev = kev.in_kev
        kev_date_added = kev.kev_date_added

        return CveMergedPayload(
            cve_id=cve_id,
            description=description,
            cvss_base_score=cvss_base_score,
            cvss_severity=cvss_severity,
            epss_score=epss_score,
            epss_percentile=epss_percentile,
            in_kev=in_kev,
            kev_date_added=kev_date_added,
            nvd_last_modified=nvd_last_modified,
            cpe_matches=cpe_matches,
            nvd_provenance=nvd.provenance,
            epss_provenance=epss.provenance,
            kev_provenance=kev.provenance,
        )
