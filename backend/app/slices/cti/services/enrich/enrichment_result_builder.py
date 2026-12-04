"""Stage-4 result payload builders."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from app.slices.cti.dto.enrich_dto import Stage5DispatchPayload
from app.slices.cti.models import CtiArticle, Cve


class EnrichmentResultBuilder:
    def build_stage5_payload(
        self,
        *,
        article: CtiArticle,
        job_id: UUID,
        cves: list[Cve],
        iocs: list[dict],
        entities: list[dict],
        tags: list[dict],
        attack_techniques: list[dict],
        extract_job_id: str,
        cleaner_provenance: dict,
        is_partial: bool = False,
    ) -> Stage5DispatchPayload:
        nvd_statuses = [((cve.nvd_provenance or {}).get("status")) for cve in cves]
        epss_statuses = [((cve.epss_provenance or {}).get("status")) for cve in cves]
        kev_statuses = [((cve.kev_provenance or {}).get("status")) for cve in cves]

        return Stage5DispatchPayload(
            article_id=str(article.id),
            source_id=str(article.source_id),
            canonical_url=article.canonical_url,
            content_hash=article.content_hash,
            language=article.language,
            word_count=article.word_count,
            paragraph_count=article.paragraph_count,
            enrich_job_id=str(job_id),
            processed_at=datetime.now(UTC).isoformat(),
            enrichment_status="partial" if is_partial else "full",
            cves=[
                {
                    "cve_id": cve.cve_id,
                    "description": cve.description,
                    "cvss_base_score": cve.cvss_base_score,
                    "cvss_severity": cve.cvss_severity,
                    "epss_score": cve.epss_score,
                    "epss_percentile": cve.epss_percentile,
                    "in_kev": cve.in_kev,
                    "kev_date_added": cve.kev_date_added.isoformat() if cve.kev_date_added else None,
                    "nvd_last_modified": cve.nvd_last_modified.isoformat() if cve.nvd_last_modified else None,
                    "cpe_matches": cve.cpe_matches or [],
                    "nvd_provenance": cve.nvd_provenance or {},
                    "epss_provenance": cve.epss_provenance or {},
                    "kev_provenance": cve.kev_provenance or {},
                }
                for cve in cves
            ],
            correlation_summary={
                "cve_count": len(cves),
                "in_kev_count": sum(1 for cve in cves if cve.in_kev),
                "nvd_statuses": nvd_statuses,
                "epss_statuses": epss_statuses,
                "kev_statuses": kev_statuses,
            },
            iocs=iocs,
            entities=entities,
            tags=tags,
            attack_techniques=attack_techniques,
            extract_job_id=extract_job_id,
            cleaner_provenance=cleaner_provenance or {},
        )
