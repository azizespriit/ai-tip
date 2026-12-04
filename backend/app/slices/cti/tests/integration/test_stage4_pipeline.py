from __future__ import annotations

from datetime import UTC, date, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from app.slices.cti.dto.enrich_dto import EnrichmentProvenance
from app.slices.cti.services.enrich import (
    CveDiscoveryService,
    CveMergeService,
    EnrichmentResultBuilder,
    EpssEnrichmentResult,
    KevMatchResult,
    NvdEnrichmentResult,
    Stage4EnrichPipelineService,
    Stage4EnrichRequest,
)


class _DummyDb:
    def commit(self):
        return None

    def rollback(self):
        return None

    def flush(self):
        return None


class _FakeArticleRepository:
    def __init__(self, article):
        self.article = article

    @property
    def db(self):
        return _DummyDb()

    def get_article_by_id(self, article_id: UUID):
        return self.article if self.article.id == article_id else None

    def mark_enriched(self, article, *, commit: bool = True):  # noqa: ARG002
        article.status = "enriched"
        article.updated_at = datetime.now(UTC)
        return article

    def mark_enrich_failed(self, article, *, error_message: str, commit: bool = True):  # noqa: ARG002
        article.status = "failed"
        article.clean_error = error_message
        return article


class _FakeCveRepository:
    def __init__(self):
        self.rows: dict[str, SimpleNamespace] = {}

    def get_by_cve_id(self, *, cve_id: str):
        return self.rows.get(cve_id)

    def upsert(self, *, payload: dict, commit: bool = False):  # noqa: ARG002
        existing = self.rows.get(payload["cve_id"])
        if existing is None:
            row = SimpleNamespace(id=uuid4(), **payload)
            self.rows[payload["cve_id"]] = row
            return row
        for key, value in payload.items():
            setattr(existing, key, value)
        return existing


class _FakeArticleCveRepository:
    def __init__(self):
        self.links: set[tuple[UUID, UUID]] = set()

    def ensure_link(self, *, article_id: UUID, cve_id: UUID, commit: bool = False):  # noqa: ARG002
        self.links.add((article_id, cve_id))
        return SimpleNamespace(article_id=article_id, cve_id=cve_id)


class _FakeIngestionJobRepository:
    def __init__(self):
        self.jobs: dict[UUID, SimpleNamespace] = {}

    def create_enrich_job(self, *, source_id: UUID | None):
        job = SimpleNamespace(
            id=uuid4(),
            source_id=source_id,
            status="running",
            articles_fetched=0,
            articles_processed=0,
            articles_failed=0,
            error_message=None,
        )
        self.jobs[job.id] = job
        return job

    def increment_fetched(self, job, *, by: int = 1):
        job.articles_fetched += by

    def increment_processed(self, job, *, by: int = 1):
        job.articles_processed += by

    def increment_failed(self, job, *, by: int = 1):
        job.articles_failed += by

    def complete_job(self, job):
        job.status = "completed"
        return job

    def fail_job(self, job, *, error_message: str | None = None):
        job.status = "failed"
        job.error_message = error_message
        return job


class _FakeIngestionJobEventRepository:
    def __init__(self):
        self.events: list[dict] = []

    def create_event(self, *, job_id, event_kind, stage, article_id=None, decision=None, reason=None, metadata=None):
        self.events.append({
            "job_id": job_id,
            "event_kind": event_kind,
            "stage": stage,
            "article_id": article_id,
            "decision": decision,
            "reason": reason,
            "metadata": metadata,
        })


class _FakeArticlePipelineService:
    def __init__(self):
        self.stage5_events: list[dict] = []

    def dispatch_stage5_embed(self, **kwargs):
        self.stage5_events.append(kwargs)


class _FakeNvdService:
    def __init__(self, *, status: str = "ok"):
        self.status = status

    def enrich(self, *, cve_id: str):
        if self.status == "not_found":
            return NvdEnrichmentResult(
                description=None,
                cvss_base_score=None,
                cvss_severity=None,
                nvd_last_modified=None,
                cpe_matches=[],
                provenance=EnrichmentProvenance(source="nvd", status="not_found", fetched_at=datetime.now(UTC).isoformat()),
            )
        return NvdEnrichmentResult(
            description=f"NVD desc for {cve_id}",
            cvss_base_score=8.1,
            cvss_severity="high",
            nvd_last_modified=datetime.now(UTC),
            cpe_matches=[{"criteria": "cpe:/a:vendor:product:1"}],
            provenance=EnrichmentProvenance(source="nvd", status="ok", fetched_at=datetime.now(UTC).isoformat()),
        )


class _FakeEpssService:
    def __init__(self, *, status: str = "ok"):
        self.status = status

    def enrich(self, *, cve_id: str, existing_cve):  # noqa: ARG002
        if self.status.startswith("degraded"):
            return EpssEnrichmentResult(
                epss_score=existing_cve.epss_score if existing_cve else None,
                epss_percentile=existing_cve.epss_percentile if existing_cve else None,
                provenance=EnrichmentProvenance(source="epss", status=self.status, fetched_at=datetime.now(UTC).isoformat()),
            )
        return EpssEnrichmentResult(
            epss_score=0.87,
            epss_percentile=0.96,
            provenance=EnrichmentProvenance(source="epss", status="ok", fetched_at=datetime.now(UTC).isoformat()),
        )


class _FakeKevService:
    def __init__(self, *, in_kev: bool = False):
        self.in_kev = in_kev

    def match(self, *, cve_id: str, existing_cve):  # noqa: ARG002
        return KevMatchResult(
            in_kev=self.in_kev,
            kev_date_added=date(2026, 3, 1) if self.in_kev else None,
            provenance=EnrichmentProvenance(source="kev", status="ok_local", fetched_at=datetime.now(UTC).isoformat()),
        )


def _request(article_id: UUID, source_id: UUID) -> Stage4EnrichRequest:
    return Stage4EnrichRequest(
        article_id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/enriched",
        content_hash="abc123",
        language="en",
        word_count=220,
        paragraph_count=4,
        extract_job_id=uuid4(),
        processed_at=datetime.now(UTC).isoformat(),
        iocs=[{"ioc_type": "cve", "value": "CVE-2026-9001"}],
        entities=[{"entity_type": "apt_group", "value": "APT29", "confidence": 0.9}],
        tags=[{"label": "Vulnerability", "score": 0.8}],
        attack_techniques=[{"technique_id": "T1190", "technique_name": "Exploit Public-Facing App"}],
        cve_candidates=["CVE-2026-9001", "cve-2026-9001"],
        cleaner_provenance={"cleaner_used": "trafilatura"},
    )


def _build_pipeline(article, *, nvd_status: str = "ok", epss_status: str = "ok", in_kev: bool = False):
    article_repo = _FakeArticleRepository(article)
    cve_repo = _FakeCveRepository()
    article_cve_repo = _FakeArticleCveRepository()
    jobs = _FakeIngestionJobRepository()
    events = _FakeIngestionJobEventRepository()
    stage5 = _FakeArticlePipelineService()
    service = Stage4EnrichPipelineService(
        article_repository=article_repo,
        cve_repository=cve_repo,
        article_cve_repository=article_cve_repo,
        ingestion_job_repository=jobs,
        ingestion_job_event_repository=events,
        discovery_service=CveDiscoveryService(),
        nvd_service=_FakeNvdService(status=nvd_status),
        epss_service=_FakeEpssService(status=epss_status),
        kev_service=_FakeKevService(in_kev=in_kev),
        merge_service=CveMergeService(),
        result_builder=EnrichmentResultBuilder(),
        article_pipeline_service=stage5,
    )
    return service, cve_repo, article_cve_repo, jobs, events, stage5


def test_stage4_pipeline_enriches_cves_and_dispatches_stage5() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/enriched",
        content_hash="abc123",
        language="en",
        word_count=220,
        paragraph_count=4,
        status="extracted",
        cleaner_provenance={"cleaner_used": "trafilatura"},
        updated_at=datetime.now(UTC),
    )
    service, cve_repo, article_cve_repo, jobs, events, stage5 = _build_pipeline(article, in_kev=True)

    result = service.run(_request(article_id, source_id))

    assert result.status == "enriched"
    assert result.cve_count == 1
    assert result.partial is False
    assert result.dispatched_to_stage5 is True
    assert article.status == "enriched"
    assert "CVE-2026-9001" in cve_repo.rows
    assert len(article_cve_repo.links) == 1
    assert len(stage5.stage5_events) == 1
    payload = stage5.stage5_events[0]
    assert payload["article_id"] == str(article_id)
    assert payload["enrichment_status"] == "full"
    assert payload["cves"][0]["cve_id"] == "CVE-2026-9001"
    assert payload["iocs"]

    job = next(iter(jobs.jobs.values()))
    assert job.status == "completed"
    assert job.articles_fetched == 1
    assert job.articles_processed == 1
    assert job.articles_failed == 0

    # Event trail assertions
    cve_events = [e for e in events.events if e["event_kind"] == "item_cve_enriched"]
    assert len(cve_events) == 1
    article_events = [e for e in events.events if e["event_kind"] == "item_enriched"]
    assert len(article_events) == 1


def test_stage4_pipeline_partial_enrichment_still_dispatches() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/partial",
        content_hash="def456",
        language="en",
        word_count=160,
        paragraph_count=3,
        status="extracted",
        cleaner_provenance={},
        updated_at=datetime.now(UTC),
    )
    service, _, _, _, events, stage5 = _build_pipeline(article, nvd_status="not_found", epss_status="degraded_api_unavailable")

    result = service.run(_request(article_id, source_id))

    assert result.status == "enriched"
    assert result.partial is True
    assert result.dispatched_to_stage5 is True
    assert len(stage5.stage5_events) == 1
    assert stage5.stage5_events[0]["enrichment_status"] == "partial"

    # Partial decision recorded in event trail
    cve_events = [e for e in events.events if e["event_kind"] == "item_cve_enriched"]
    assert len(cve_events) == 1
    assert cve_events[0]["decision"] == "partial"


def test_stage4_pipeline_terminal_skip_is_idempotent() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/already-enriched",
        content_hash="ghi789",
        language="en",
        word_count=130,
        paragraph_count=2,
        status="enriched",
        cleaner_provenance={},
        updated_at=datetime.now(UTC),
    )
    service, _, _, jobs, events, stage5 = _build_pipeline(article)

    result = service.run(_request(article_id, source_id))

    assert result.skip_reason == "already_terminal"
    assert result.dispatched_to_stage5 is False
    assert len(stage5.stage5_events) == 0
    job = next(iter(jobs.jobs.values()))
    assert job.status == "completed"

    # Skip event recorded
    skip_events = [e for e in events.events if e["event_kind"] == "item_enrich_skipped"]
    assert len(skip_events) == 1
    assert skip_events[0]["decision"] == "skipped_terminal"
