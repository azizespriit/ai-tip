from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from app.slices.cti.services.clean.article_body_extraction_service import ArticleBodyExtractionService
from app.slices.cti.services.clean.content_quality_service import USABILITY_REJECTED, USABILITY_USABLE
from app.slices.cti.services.clean.language_detection_service import LanguageDetectionService
from app.slices.cti.services.clean.stage2_clean_pipeline_service import Stage2CleanPipelineService
from app.slices.cti.services.clean.text_normalization_service import TextNormalizationService


class _FakeArticleRepository:
    def __init__(self, article):
        self.article = article
        self.by_hash: dict[str, SimpleNamespace] = {}

    def get_article_by_id(self, article_id: UUID):
        if self.article.id == article_id:
            return self.article
        return None

    def get_article_by_canonical_url(self, canonical_url: str):
        if self.article.canonical_url == canonical_url:
            return self.article
        return None

    def get_article_by_content_hash(self, content_hash: str):
        return self.by_hash.get(content_hash)

    def update_clean_result(self, article, **kwargs):
        for key, value in kwargs.items():
            setattr(article, key, value)
        return article

    def mark_clean_failed(self, article, *, clean_error: str):
        article.status = "failed"
        article.clean_error = clean_error
        return article


class _FakeRawArtifactRepository:
    def __init__(self, artifact):
        self.artifact = artifact

    def get_by_id(self, artifact_id: UUID):
        if self.artifact.id == artifact_id:
            return self.artifact
        return None


class _FakeIngestionJobRepository:
    def __init__(self):
        self.jobs: dict[UUID, SimpleNamespace] = {}

    def create_clean_job(self, *, source_id: UUID | None):
        job = SimpleNamespace(
            id=uuid4(),
            source_id=source_id,
            status="running",
            job_type="clean",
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


class _FakeArticlePipelineService:
    def __init__(self):
        self.stage3_events: list[dict] = []

    def dispatch_stage3_extract(self, **kwargs):
        self.stage3_events.append(kwargs)


class _FixedHashService:
    def __init__(self, value: str):
        self.value = value

    def compute(self, cleaned_text: str) -> str:  # noqa: ARG002
        return self.value


def _build_html_text_block(word: str, count: int) -> str:
    return " ".join([word] * count)


def _make_pipeline(article_repo, artifact_repo, job_repo, pipeline_service, hash_service=None):
    from app.slices.cti.services.clean.content_hash_service import ContentHashService
    from app.slices.cti.services.clean.content_quality_service import ContentQualityService
    from app.slices.cti.services.clean.source_specific_cleaning_service import SourceSpecificCleaningService

    return Stage2CleanPipelineService(
        article_repository=article_repo,
        raw_artifact_repository=artifact_repo,
        ingestion_job_repository=job_repo,
        extraction_service=ArticleBodyExtractionService(),
        normalization_service=TextNormalizationService(),
        source_specific_cleaning_service=SourceSpecificCleaningService(),
        language_detection_service=LanguageDetectionService(),
        quality_service=ContentQualityService(),
        content_hash_service=hash_service or ContentHashService(),
        article_pipeline_service=pipeline_service,
    )


def test_stage2_pipeline_cleaned_dispatches_stage3_rich_payload() -> None:
    article_id = uuid4()
    source_id = uuid4()
    artifact_id = uuid4()
    raw_html = (
        "<html><body>"
        f"<p>{_build_html_text_block('security', 55)}</p>"
        f"<p>{_build_html_text_block('malware', 55)}</p>"
        f"<p>{_build_html_text_block('cve', 55)}</p>"
        "</body></html>"
    )
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/a",
        raw_content=raw_html,
        cleaned_content=None,
        status="raw",
        usability_decision=None,
    )
    artifact = SimpleNamespace(
        id=artifact_id,
        source_id=source_id,
        source_name="Test Source",
        summary=None,
        raw_content=raw_html,
        raw_payload=None,
        content_type="text/html",
        fetched_at=datetime.now(UTC),
    )

    article_repo = _FakeArticleRepository(article)
    artifact_repo = _FakeRawArtifactRepository(artifact)
    jobs = _FakeIngestionJobRepository()
    stage3 = _FakeArticlePipelineService()
    service = _make_pipeline(article_repo, artifact_repo, jobs, stage3)

    result = service.run(article_id=article_id, artifact_id=artifact_id, source_id=source_id)

    assert result.status == "cleaned"
    assert result.usability_decision == USABILITY_USABLE
    assert result.dispatched_to_stage3 is True
    assert len(stage3.stage3_events) == 1
    payload = stage3.stage3_events[0]
    assert payload["article_id"] == article_id
    assert payload["usability_decision"] == USABILITY_USABLE
    assert payload["word_count"] >= 150
    assert payload["paragraph_count"] >= 3
    assert isinstance(payload["cleaned_content"], str) and payload["cleaned_content"]

    job = next(iter(jobs.jobs.values()))
    assert job.status == "completed"
    assert job.articles_fetched == 1
    assert job.articles_processed == 1
    assert job.articles_failed == 0


def test_stage2_pipeline_non_english_rejected_no_dispatch() -> None:
    article_id = uuid4()
    source_id = uuid4()
    artifact_id = uuid4()
    raw_html = (
        "<html><body>"
        "<p>Bonjour ceci est un article long en francais avec beaucoup de mots sans orientation anglaise notable.</p>"
        "<p>Nous parlons de securite informatique et de campagnes malveillantes dans plusieurs phrases detaillees.</p>"
        "<p>Ce texte devrait etre refuse par la politique english only du MVP stage two.</p>"
        "</body></html>"
    )
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/fr",
        raw_content=raw_html,
        cleaned_content=None,
        status="raw",
        usability_decision=None,
    )
    artifact = SimpleNamespace(
        id=artifact_id,
        source_id=source_id,
        source_name="Test Source",
        summary=None,
        raw_content=raw_html,
        raw_payload=None,
        content_type="text/html",
        fetched_at=datetime.now(UTC),
    )

    article_repo = _FakeArticleRepository(article)
    artifact_repo = _FakeRawArtifactRepository(artifact)
    jobs = _FakeIngestionJobRepository()
    stage3 = _FakeArticlePipelineService()
    service = _make_pipeline(article_repo, artifact_repo, jobs, stage3)

    result = service.run(article_id=article_id, artifact_id=artifact_id, source_id=source_id)
    assert result.status == "rejected"
    assert result.usability_decision == USABILITY_REJECTED
    assert result.dispatched_to_stage3 is False
    assert article.clean_error == "lang_gate:non_english"
    assert len(stage3.stage3_events) == 0


def test_stage2_pipeline_duplicate_hash_rejected_no_dispatch() -> None:
    article_id = uuid4()
    source_id = uuid4()
    artifact_id = uuid4()
    raw_html = (
        "<html><body>"
        f"<p>{_build_html_text_block('security', 55)}</p>"
        f"<p>{_build_html_text_block('malware', 55)}</p>"
        f"<p>{_build_html_text_block('cve', 55)}</p>"
        "</body></html>"
    )
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/dup",
        raw_content=raw_html,
        cleaned_content=None,
        status="raw",
        usability_decision=None,
    )
    artifact = SimpleNamespace(
        id=artifact_id,
        source_id=source_id,
        source_name="Test Source",
        summary=None,
        raw_content=raw_html,
        raw_payload=None,
        content_type="text/html",
        fetched_at=datetime.now(UTC),
    )

    article_repo = _FakeArticleRepository(article)
    article_repo.by_hash["dup-hash"] = SimpleNamespace(id=uuid4())
    artifact_repo = _FakeRawArtifactRepository(artifact)
    jobs = _FakeIngestionJobRepository()
    stage3 = _FakeArticlePipelineService()
    service = _make_pipeline(
        article_repo,
        artifact_repo,
        jobs,
        stage3,
        hash_service=_FixedHashService("dup-hash"),
    )

    result = service.run(article_id=article_id, artifact_id=artifact_id, source_id=source_id)
    assert result.status == "rejected"
    assert result.dispatched_to_stage3 is False
    assert article.clean_error == "dedup:duplicate_content_hash"
    assert len(stage3.stage3_events) == 0


def test_stage2_pipeline_degraded_dispatches_to_stage3() -> None:
    """Degraded articles (e.g. RSS summaries behind CDNs) should still be
    dispatched to Stage 3 for IOC/entity extraction."""
    article_id = uuid4()
    source_id = uuid4()
    artifact_id = uuid4()
    hint_words = ["the", "and", "for", "with", "this", "that", "from", "attack", "malware", "security"]
    summary_text = " ".join(hint_words * 9)
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/degraded",
        raw_content=None,
        cleaned_content=None,
        status="raw",
        usability_decision=None,
    )
    artifact = SimpleNamespace(
        id=artifact_id,
        source_id=source_id,
        source_name="Test Source",
        summary=summary_text,
        raw_content=None,
        raw_payload=None,
        content_type="application/xml",
        fetched_at=datetime.now(UTC),
    )

    article_repo = _FakeArticleRepository(article)
    artifact_repo = _FakeRawArtifactRepository(artifact)
    jobs = _FakeIngestionJobRepository()
    stage3 = _FakeArticlePipelineService()
    service = _make_pipeline(article_repo, artifact_repo, jobs, stage3)

    result = service.run(article_id=article_id, artifact_id=artifact_id, source_id=source_id)
    assert result.status == "cleaned"
    assert result.usability_decision == "degraded"
    assert result.dispatched_to_stage3 is True
    assert len(stage3.stage3_events) == 1
