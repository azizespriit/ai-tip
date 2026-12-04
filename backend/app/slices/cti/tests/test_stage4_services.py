from __future__ import annotations

from datetime import UTC, date, datetime
from types import SimpleNamespace
from uuid import uuid4

from app.slices.cti.dto.enrich_dto import EnrichmentProvenance
from app.slices.cti.services.enrich import (
    CveDiscoveryService,
    CveMergeService,
    EnrichmentResultBuilder,
    EpssEnrichmentResult,
    KevMatchResult,
    NvdEnrichmentResult,
)


def test_stage4_cve_discovery_normalizes_and_deduplicates() -> None:
    service = CveDiscoveryService()
    discovered = service.discover(
        cve_candidates=["cve-2026-1000", "CVE-2026-1000", "not-a-cve"],
        iocs=[
            {"ioc_type": "domain", "value": "evil.example"},
            {"ioc_type": "cve", "value": "cve-2026-2000"},
            {"ioc_type": "cve", "value": "CVE-2026-2000"},
        ],
    )
    assert discovered == ["CVE-2026-1000", "CVE-2026-2000"]


def test_stage4_merge_source_authoritative_field_ownership() -> None:
    existing = SimpleNamespace(
        description="old",
        cvss_base_score=4.0,
        cvss_severity="medium",
        epss_score=0.12,
        epss_percentile=0.45,
        in_kev=False,
        kev_date_added=None,
        nvd_last_modified=None,
        cpe_matches=[{"criteria": "cpe:/a:legacy:legacy:1"}],
    )
    nvd = NvdEnrichmentResult(
        description="new description",
        cvss_base_score=9.8,
        cvss_severity="critical",
        nvd_last_modified=datetime(2026, 3, 29, 10, 0, tzinfo=UTC),
        cpe_matches=[{"criteria": "cpe:/a:vendor:product:2"}],
        provenance=EnrichmentProvenance(source="nvd", status="ok", fetched_at="2026-03-29T10:00:00+00:00"),
    )
    epss = EpssEnrichmentResult(
        epss_score=0.91,
        epss_percentile=0.99,
        provenance=EnrichmentProvenance(source="epss", status="ok", fetched_at="2026-03-29T10:00:00+00:00"),
    )
    kev = KevMatchResult(
        in_kev=True,
        kev_date_added=date(2026, 3, 1),
        provenance=EnrichmentProvenance(source="kev", status="ok_local", fetched_at="2026-03-29T10:00:00+00:00"),
    )

    merged = CveMergeService().merge(
        cve_id="CVE-2026-9999",
        existing=existing,
        nvd=nvd,
        epss=epss,
        kev=kev,
    )

    assert merged.cve_id == "CVE-2026-9999"
    assert merged.description == "new description"
    assert merged.cvss_base_score == 9.8
    assert merged.cvss_severity == "critical"
    assert merged.epss_score == 0.91
    assert merged.epss_percentile == 0.99
    assert merged.in_kev is True
    assert merged.kev_date_added == date(2026, 3, 1)
    assert merged.cpe_matches == [{"criteria": "cpe:/a:vendor:product:2"}]


def test_stage4_result_builder_marks_partial_from_provenance() -> None:
    article = SimpleNamespace(
        id="a1",
        source_id="s1",
        canonical_url="https://example.com/article",
        content_hash="abc",
        language="en",
        word_count=200,
        paragraph_count=4,
    )
    cves = [
        SimpleNamespace(
            cve_id="CVE-2026-1111",
            description="desc",
            cvss_base_score=7.2,
            cvss_severity="high",
            epss_score=0.8,
            epss_percentile=0.9,
            in_kev=False,
            kev_date_added=None,
            nvd_last_modified=None,
            cpe_matches=[],
            nvd_provenance={"status": "ok"},
            epss_provenance={"status": "degraded_api_unavailable"},
            kev_provenance={"status": "ok_local"},
        )
    ]
    payload = EnrichmentResultBuilder().build_stage5_payload(
        article=article,
        job_id=uuid4(),
        cves=cves,
        iocs=[],
        entities=[],
        tags=[],
        attack_techniques=[],
        extract_job_id=str(uuid4()),
        cleaner_provenance={},
        is_partial=True,
    )
    assert payload.enrichment_status == "partial"
    assert payload.correlation_summary["cve_count"] == 1
