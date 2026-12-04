from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from app.slices.cti.enums import Stage5Decision
from app.slices.cti.services.embed import (
    EmbeddingRetryService,
    EmbeddingTextBuilderService,
    QdrantPayloadBuilderService,
    RetryableEmbeddingError,
    Stage5EligibilityService,
    Stage5EmbedPipelineService,
    Stage5EmbedRequest,
    Stage5PersistenceService,
)


# ---------------------------------------------------------------------------
# Fake repositories & services
# ---------------------------------------------------------------------------


class _FakeArticleRepository:
    def __init__(self, article):
        self.article = article

    def get_article_by_id(self, article_id: UUID):
        return self.article if self.article.id == article_id else None

    def mark_embedded(
        self,
        article,
        *,
        qdrant_point_id: str,
        embedding_model: str | None = None,
        embedding_text_hash: str | None = None,
        embedding_text_version: str | None = None,
        vector_dimension: int | None = None,
        last_indexed_at=None,
        commit: bool = True,  # noqa: ARG002
    ):
        article.status = "embedded"
        article.qdrant_point_id = qdrant_point_id
        article.embedding_model = embedding_model
        article.embedding_text_hash = embedding_text_hash
        article.embedding_text_version = embedding_text_version
        article.vector_dimension = vector_dimension
        article.updated_at = datetime.now(UTC)
        return article

    def mark_embed_deferred(self, article, *, error_message: str, commit: bool = True):  # noqa: ARG002
        if article.status != "embedded":
            article.status = "enriched"
        article.embed_error = error_message
        article.updated_at = datetime.now(UTC)
        return article


class _FakeSourceRepository:
    def __init__(self, source):
        self.source = source

    def get_source_by_id(self, source_id: UUID):
        return self.source if self.source.id == source_id else None


class _FakeArticleTagRepository:
    def list_for_article(self, *, article_id: UUID):  # noqa: ARG002
        return []


class _FakeIocRepository:
    def list_for_article(self, *, article_id: UUID):  # noqa: ARG002
        return []


class _FakeIngestionJobRepository:
    def __init__(self):
        self.jobs = {}

    def create_embed_job(self, *, source_id: UUID | None):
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


class _FakeEventRepository:
    def __init__(self):
        self.events: list[dict] = []

    def create_event(self, *, job_id, article_id=None, artifact_id=None, event_kind, stage, decision=None, reason=None, metadata=None):
        self.events.append({
            "job_id": job_id,
            "article_id": article_id,
            "event_kind": event_kind,
            "stage": stage,
            "decision": decision,
            "reason": reason,
            "metadata": metadata,
        })
        return SimpleNamespace(id=uuid4())


class _FakeEmbeddingService:
    def __init__(self, *, fail: bool = False, model_name: str = "test-model"):
        self.fail = fail
        self.calls = 0
        self.model_name = model_name

    def vector_dimension(self) -> int:
        return 3

    def encode(self, *, text: str):  # noqa: ARG002
        self.calls += 1
        if self.fail:
            raise RetryableEmbeddingError("embed temporary failure")
        return [0.1, 0.2, 0.3]


class _FakeQdrantUpsertService:
    def __init__(self, *, fail: bool = False):
        self.fail = fail
        self.calls = 0

    def upsert(self, *, article_id: str, vector: list[float], payload: dict):  # noqa: ARG002
        self.calls += 1
        if self.fail:
            raise RetryableEmbeddingError("qdrant temporary failure")
        return article_id


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_article(article_id, source_id, *, status="enriched", cleaned_content="line one\n\nline two"):
    return SimpleNamespace(
        id=article_id,
        source_id=source_id,
        title="Threat report",
        canonical_url="https://example.com/threat",
        canonical_summary=None,
        canonical_analysis_text=None,
        content_hash="abc123",
        cleaned_content=cleaned_content,
        status=status,
        language="en",
        word_count=200,
        paragraph_count=4,
        published_at=None,
        quality_composite_score=0.75,
        qdrant_point_id=None,
        embedding_model=None,
        embedding_text_hash=None,
        embedding_text_version=None,
        vector_dimension=None,
        embed_error=None,
        updated_at=datetime.now(UTC),
        clean_error=None,
    )


def _request(article_id: UUID, source_id: UUID, *, force_reembed: bool = False) -> Stage5EmbedRequest:
    return Stage5EmbedRequest(
        article_id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/threat",
        content_hash="abc123",
        language="en",
        word_count=200,
        paragraph_count=4,
        enrich_job_id=uuid4(),
        processed_at=datetime.now(UTC).isoformat(),
        enrichment_status="full",
        cves=[],
        correlation_summary={},
        iocs=[{"ioc_type": "cve", "value": "CVE-2026-9001"}],
        entities=[],
        tags=[{"label": "Ransomware", "score": 0.9}],
        attack_techniques=[],
        extract_job_id=None,
        cleaner_provenance={},
        force_reembed=force_reembed,
    )


def _build_service(article, source, *, embed_fail: bool = False, upsert_fail: bool = False):
    jobs = _FakeIngestionJobRepository()
    events = _FakeEventRepository()
    embedding = _FakeEmbeddingService(fail=embed_fail)
    upsert = _FakeQdrantUpsertService(fail=upsert_fail)
    article_repo = _FakeArticleRepository(article)
    service = Stage5EmbedPipelineService(
        article_repository=article_repo,
        source_repository=_FakeSourceRepository(source),
        article_tag_repository=_FakeArticleTagRepository(),
        ioc_repository=_FakeIocRepository(),
        ingestion_job_repository=jobs,
        event_repository=events,
        eligibility_service=Stage5EligibilityService(text_version="v1"),
        text_builder_service=EmbeddingTextBuilderService(max_chars=6000, text_version="v1"),
        embedding_service=embedding,
        payload_builder_service=QdrantPayloadBuilderService(),
        qdrant_upsert_service=upsert,
        persistence_service=Stage5PersistenceService(article_repository=article_repo),
        retry_service=EmbeddingRetryService(max_attempts=1, base_seconds=0.1, max_seconds=0.1),
    )
    return service, jobs, events, embedding, upsert


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_stage5_pipeline_embeds_and_marks_article_embedded() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = _make_article(article_id, source_id)
    source = SimpleNamespace(id=source_id, name="BleepingComputer", source_type="rss")
    service, jobs, events, embedding, upsert = _build_service(article, source)

    result = service.run(_request(article_id, source_id))

    assert result.status == "embedded"
    assert result.embedded is True
    assert result.decision in {Stage5Decision.EMBEDDED, Stage5Decision.REINDEX}
    assert result.qdrant_point_id == str(article_id)
    assert embedding.calls == 1
    assert upsert.calls == 1
    assert article.status == "embedded"
    assert article.qdrant_point_id == str(article_id)
    assert article.embedding_model == "test-model"
    assert article.embedding_text_hash is not None
    job = next(iter(jobs.jobs.values()))
    assert job.status == "completed"
    assert job.articles_fetched == 1
    assert job.articles_processed == 1
    assert job.articles_failed == 0
    # Event trail
    assert len(events.events) == 1
    assert events.events[0]["event_kind"] == "ITEM_EMBEDDED"


def test_stage5_pipeline_missing_cleaned_content_raises() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = _make_article(article_id, source_id, cleaned_content=None)
    source = SimpleNamespace(id=source_id, name="BleepingComputer", source_type="rss")
    service, jobs, events, embedding, upsert = _build_service(article, source)

    try:
        service.run(_request(article_id, source_id))
    except Exception:
        pass
    else:
        raise AssertionError("expected stage5 run failure")

    assert embedding.calls == 0
    assert upsert.calls == 0
    job = next(iter(jobs.jobs.values()))
    assert job.status == "failed"
    assert job.articles_fetched == 1
    assert job.articles_failed == 1


def test_stage5_pipeline_already_embedded_skip_when_hash_matches() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = _make_article(article_id, source_id, status="embedded")
    article.qdrant_point_id = str(article_id)
    # Pre-compute text hash for the test content
    text_builder = EmbeddingTextBuilderService(max_chars=6000, text_version="v1")
    text_result = text_builder.build(
        title="Threat report", summary=None, cleaned_content="line one\n\nline two", analysis_text=None,
        tags=[{"label": "Ransomware", "score": 0.9}],
        cves=[], attack_techniques=[], entities=[],
    )
    article.embedding_text_hash = text_result.text_hash
    article.embedding_text_version = "v1"

    source = SimpleNamespace(id=source_id, name="BleepingComputer", source_type="rss")
    service, jobs, events, embedding, upsert = _build_service(article, source)

    result = service.run(_request(article_id, source_id, force_reembed=False))

    assert result.embedded is False
    assert result.decision == Stage5Decision.SKIPPED_ALREADY_INDEXED
    assert embedding.calls == 0
    assert upsert.calls == 0
    job = next(iter(jobs.jobs.values()))
    assert job.status == "completed"
    assert job.articles_processed == 1
    # Event trail
    assert len(events.events) == 1
    assert events.events[0]["event_kind"] == "ITEM_EMBED_SKIPPED"


def test_stage5_pipeline_force_reembed_overwrites() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = _make_article(article_id, source_id, status="embedded")
    article.qdrant_point_id = str(article_id)
    article.embedding_text_hash = "old_hash"
    article.embedding_text_version = "v1"

    source = SimpleNamespace(id=source_id, name="BleepingComputer", source_type="rss")
    service, _jobs, events, embedding, upsert = _build_service(article, source)

    result = service.run(_request(article_id, source_id, force_reembed=True))

    assert result.embedded is True
    assert result.decision == Stage5Decision.EMBEDDED
    assert embedding.calls == 1
    assert upsert.calls == 1
    assert result.qdrant_point_id == str(article_id)
    assert len(events.events) == 1
    assert events.events[0]["event_kind"] == "ITEM_EMBEDDED"


def test_stage5_pipeline_reindex_on_hash_change() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = _make_article(article_id, source_id, status="embedded")
    article.qdrant_point_id = str(article_id)
    article.embedding_text_hash = "stale_hash"
    article.embedding_text_version = "v1"

    source = SimpleNamespace(id=source_id, name="BleepingComputer", source_type="rss")
    service, _jobs, events, embedding, upsert = _build_service(article, source)

    result = service.run(_request(article_id, source_id))

    assert result.embedded is True
    assert result.decision == Stage5Decision.REINDEX
    assert embedding.calls == 1
    assert upsert.calls == 1


def test_stage5_pipeline_upsert_failure_keeps_article_enriched() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = _make_article(article_id, source_id)
    source = SimpleNamespace(id=source_id, name="BleepingComputer", source_type="rss")
    service, jobs, _events, _embedding, _upsert = _build_service(article, source, upsert_fail=True)

    try:
        service.run(_request(article_id, source_id))
    except RetryableEmbeddingError:
        pass
    else:
        raise AssertionError("expected RetryableEmbeddingError")

    assert article.status == "enriched"
    assert article.qdrant_point_id is None
    job = next(iter(jobs.jobs.values()))
    assert job.status == "failed"
    assert job.articles_failed == 1


def test_stage5_pipeline_not_eligible_status_skips() -> None:
    article_id = uuid4()
    source_id = uuid4()
    article = _make_article(article_id, source_id, status="raw")
    source = SimpleNamespace(id=source_id, name="BleepingComputer", source_type="rss")
    service, jobs, events, embedding, upsert = _build_service(article, source)

    # Build a request with valid enrichment_status to isolate the status check
    req = _request(article_id, source_id)
    result = service.run(req)

    assert result.embedded is False
    assert result.decision == Stage5Decision.SKIPPED_NOT_ELIGIBLE
    assert embedding.calls == 0
    assert upsert.calls == 0
    assert len(events.events) == 1
    assert events.events[0]["event_kind"] == "ITEM_EMBED_SKIPPED"
