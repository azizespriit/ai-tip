from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.slices.cti.repositories import DuplicateRawArtifactError
from app.slices.cti.services.fetch.fetch_result_builder import RawArtifactCandidate
from app.slices.cti.services.orchestration.ingestion_orchestrator import IngestionOrchestrator
from app.slices.cti.workers import ingestion_tasks
from app.slices.cti.workers import scheduler_tasks


class _FakeSourceRepository:
    def __init__(self, source):
        self.source = source

    def get_source_by_id(self, source_id: UUID):
        if self.source.id == source_id:
            return self.source
        return None

    def list_due_sources(self, *, scope: str = "all"):  # noqa: ARG002
        return [self.source]

    def update_source(self, source, **kwargs):
        for key, value in kwargs.items():
            setattr(source, key, value)
        return source


class _FakeIngestionJobRepository:
    def create_fetch_job(self, *, source_id: UUID | None):
        return SimpleNamespace(
            id=uuid4(),
            source_id=source_id,
            articles_fetched=0,
            articles_processed=0,
            articles_failed=0,
            status="running",
        )

    def increment_fetched(self, job, *, by: int = 1):
        job.articles_fetched += by

    def increment_processed(self, job, *, by: int = 1):
        job.articles_processed += by

    def increment_failed(self, job, *, by: int = 1):
        job.articles_failed += by

    def complete_job(self, job):
        job.status = "completed"
        return job

    def fail_job(self, job, *, error_message: str | None = None):  # noqa: ARG002
        job.status = "failed"
        return job


class _FakeArticleRepository:
    def __init__(self):
        self.created: list[dict] = []

    def get_article_by_canonical_url(self, canonical_url: str):  # noqa: ARG002
        return None

    def create_raw_article(self, **kwargs):
        self.created.append(kwargs)
        return SimpleNamespace(id=uuid4(), canonical_url=kwargs["canonical_url"], fetched_at=kwargs["fetched_at"])


class _FakeRawArtifactRepository:
    def __init__(self):
        self.artifacts: list[SimpleNamespace] = []

    def get_by_source_item(self, *, source_id: UUID, source_item_id: str):  # noqa: ARG002
        return None

    def create_artifact(self, **kwargs):
        artifact = SimpleNamespace(id=uuid4(), **kwargs)
        self.artifacts.append(artifact)
        return artifact

    def attach_article(self, artifact, *, article_id: UUID, dispatch_to_stage2: bool):
        artifact.article_id = article_id
        artifact.dispatch_to_stage2 = dispatch_to_stage2
        return artifact


class _DuplicateRaceRawArtifactRepository(_FakeRawArtifactRepository):
    def create_artifact(self, **kwargs):
        existing = SimpleNamespace(id=uuid4(), **kwargs)
        self.artifacts.append(existing)
        raise DuplicateRawArtifactError(existing)


class _FakeFeedFetchService:
    def fetch_source(self, source):  # noqa: ARG002
        return []


class _FakeApiFetchService:
    def __init__(self, candidates: list[RawArtifactCandidate]):
        self.candidates = candidates

    def fetch_source(self, source):  # noqa: ARG002
        return self.candidates


class _FakeSourceSchedulerService:
    def select_eligible_sources(self, sources):
        return sources


class _FakeIdempotencyService:
    def acquire_source_lock(self, source_id: str):  # noqa: ARG002
        return True

    def release_source_lock(self, source_id: str):  # noqa: ARG002
        return None

    def acquire_item_lock(self, source_id: str, source_item_id: str | None, canonical_url: str | None):  # noqa: ARG002
        return True

    def release_item_lock(self, source_id: str, source_item_id: str | None, canonical_url: str | None):  # noqa: ARG002
        return None


@dataclass
class _DedupDecision:
    is_duplicate: bool
    reason: str | None = None


class _FakeDedupService:
    def precheck(self, *, source_id, source_item_id, canonical_url):  # noqa: ARG002
        return _DedupDecision(is_duplicate=False)


class _FakeCircuitBreakerService:
    def record_success(self, source_id: str):  # noqa: ARG002
        return None

    def record_failure(self, source_id: str):  # noqa: ARG002
        return None


class _FakeMetricsService:
    def source_start(self, **kwargs):  # noqa: ARG002
        return None

    def source_complete(self, **kwargs):  # noqa: ARG002
        return None

    def item_event(self, **kwargs):  # noqa: ARG002
        return None


class _FakeArticlePipelineService:
    def __init__(self):
        self.dispatched: list[dict] = []

    def dispatch_stage2_clean(self, **kwargs):
        self.dispatched.append(kwargs)


@pytest.mark.parametrize(
    ("subtype", "item_prefix"),
    [
        ("kev", "kev"),
        ("epss", "epss"),
    ],
)
def test_api_artifacts_do_not_dispatch_stage2(subtype: str, item_prefix: str) -> None:
    now = datetime.now(UTC)
    source = SimpleNamespace(
        id=uuid4(),
        name=f"{subtype.upper()} source",
        source_type="api",
        api_subtype=subtype,
        url=f"https://{subtype}.example/api",
        is_active=True,
        last_fetched_at=None,
        fetch_interval=3600,
    )
    candidate = RawArtifactCandidate(
        source_item_id=f"{item_prefix}:CVE-2026-9999",
        raw_url=source.url,
        canonical_url=None,
        title=f"{subtype.upper()} CVE-2026-9999",
        summary=None,
        raw_content=None,
        raw_payload={"cve": "CVE-2026-9999"},
        content_type="application/json",
        http_status=200,
        dispatch_to_stage2=False,
        fetched_at=now,
    )

    article_repo = _FakeArticleRepository()
    raw_repo = _FakeRawArtifactRepository()
    pipeline = _FakeArticlePipelineService()
    orchestrator = IngestionOrchestrator(
        source_repository=_FakeSourceRepository(source),
        ingestion_job_repository=_FakeIngestionJobRepository(),
        article_repository=article_repo,
        raw_artifact_repository=raw_repo,
        feed_fetch_service=_FakeFeedFetchService(),
        api_fetch_service=_FakeApiFetchService([candidate]),
        source_scheduler_service=_FakeSourceSchedulerService(),
        idempotency_service=_FakeIdempotencyService(),
        deduplication_service=_FakeDedupService(),
        circuit_breaker_service=_FakeCircuitBreakerService(),
        metrics_service=_FakeMetricsService(),
        article_pipeline_service=pipeline,
    )

    summary = orchestrator.run_source_by_id(source.id)
    assert summary.status == "completed"
    assert summary.fetched == 1
    assert summary.processed == 1
    assert summary.failed == 0
    assert len(article_repo.created) == 0
    assert len(pipeline.dispatched) == 0
    assert len(raw_repo.artifacts) == 1
    assert raw_repo.artifacts[0].dispatch_to_stage2 is False


def test_due_source_dispatch_isolation_when_one_enqueue_fails(monkeypatch) -> None:
    sources = [SimpleNamespace(id=uuid4()), SimpleNamespace(id=uuid4())]

    class _DummyDb:
        def close(self):
            return None

    class _FakeRepo:
        def __init__(self, db):  # noqa: ARG002
            pass

        def list_due_sources(self, *, scope: str = "all"):  # noqa: ARG002
            return sources

    class _FakeScheduler:
        def __init__(self, health):  # noqa: ARG002
            pass

        def select_eligible_sources(self, due_sources):
            return due_sources

    sent: list[str] = []
    call_count = {"n": 0}

    def _fake_send(source_id: str) -> None:
        call_count["n"] += 1
        if call_count["n"] == 1:
            raise RuntimeError("simulated broker enqueue failure")
        sent.append(source_id)

    monkeypatch.setattr(ingestion_tasks, "SessionLocal", lambda: _DummyDb())
    monkeypatch.setattr(ingestion_tasks, "SourceRepository", _FakeRepo)
    monkeypatch.setattr(ingestion_tasks, "SourceHealthService", lambda: object())
    monkeypatch.setattr(ingestion_tasks, "SourceSchedulerService", _FakeScheduler)
    monkeypatch.setattr(ingestion_tasks.run_cti_source_fetch, "send", _fake_send)

    ingestion_tasks.run_cti_due_sources.fn("rss")

    assert call_count["n"] == 2
    assert len(sent) == 1
    assert sent[0] == str(sources[1].id)


def test_scheduler_partitions_due_source_scopes(monkeypatch) -> None:
    scopes: list[str] = []
    monkeypatch.setattr(scheduler_tasks.run_cti_due_sources, "send", lambda scope: scopes.append(scope))

    scheduler_tasks.enqueue_due_rss_sources()
    scheduler_tasks.enqueue_due_kev_sources()
    scheduler_tasks.enqueue_due_epss_sources()

    assert scopes == ["rss", "kev", "epss"]


def test_duplicate_artifact_race_is_skipped_not_failed() -> None:
    now = datetime.now(UTC)
    source = SimpleNamespace(
        id=uuid4(),
        name="Race source",
        source_type="api",
        api_subtype="kev",
        url="https://kev.example/api",
        is_active=True,
        last_fetched_at=None,
        fetch_interval=3600,
    )
    candidate = RawArtifactCandidate(
        source_item_id="kev:CVE-2026-1234",
        raw_url=source.url,
        canonical_url=None,
        title="CVE-2026-1234",
        summary=None,
        raw_content=None,
        raw_payload={"cve": "CVE-2026-1234"},
        content_type="application/json",
        http_status=200,
        dispatch_to_stage2=False,
        fetched_at=now,
    )

    article_repo = _FakeArticleRepository()
    raw_repo = _DuplicateRaceRawArtifactRepository()
    pipeline = _FakeArticlePipelineService()
    orchestrator = IngestionOrchestrator(
        source_repository=_FakeSourceRepository(source),
        ingestion_job_repository=_FakeIngestionJobRepository(),
        article_repository=article_repo,
        raw_artifact_repository=raw_repo,
        feed_fetch_service=_FakeFeedFetchService(),
        api_fetch_service=_FakeApiFetchService([candidate]),
        source_scheduler_service=_FakeSourceSchedulerService(),
        idempotency_service=_FakeIdempotencyService(),
        deduplication_service=_FakeDedupService(),
        circuit_breaker_service=_FakeCircuitBreakerService(),
        metrics_service=_FakeMetricsService(),
        article_pipeline_service=pipeline,
    )

    summary = orchestrator.run_source_by_id(source.id)
    assert summary.status == "completed"
    assert summary.fetched == 1
    assert summary.processed == 1
    assert summary.failed == 0
    assert len(article_repo.created) == 0
