from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from app.slices.cti.services.extract import (
    ArticleClassificationService,
    AttackMappingService,
    EntityExtractionService,
    EvidenceExtractionService,
    ExtractionResultBuilder,
    IocExtractionService,
    IocNormalizationService,
    IocValidationService,
    Stage3ExtractPipelineService,
    Stage3ExtractRequest,
)


class _FakeArticleRepository:
    def __init__(self, article):
        self.article = article

    @property
    def db(self):
        class _DummyDb:
            def commit(self):
                return None

            def rollback(self):
                return None

            def flush(self):
                return None

        return _DummyDb()

    def get_article_by_id(self, article_id: UUID):
        return self.article if self.article.id == article_id else None

    def mark_extracted(self, article, *, commit: bool = True):  # noqa: ARG002
        article.status = "extracted"
        article.updated_at = datetime.now(UTC)
        return article

    def mark_extract_failed(self, article, *, error_message: str, commit: bool = True):  # noqa: ARG002
        article.status = "failed"
        article.clean_error = error_message
        return article


class _FakeIngestionJobRepository:
    def __init__(self):
        self.jobs = {}

    def create_extract_job(self, *, source_id: UUID | None):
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


class _MemoryRepo:
    def __init__(self):
        self.rows: list[SimpleNamespace] = []

    def list_for_article(self, *, article_id: UUID):
        return [row for row in self.rows if row.article_id == article_id]

    def bulk_upsert(self, *, article_id: UUID, records: list[dict], commit: bool = False):  # noqa: ARG002
        output = []
        for record in records:
            row = SimpleNamespace(article_id=article_id, **record)
            self.rows.append(row)
            output.append(row)
        return output


class _FakeArticlePipelineService:
    def __init__(self):
        self.stage4_events: list[dict] = []

    def dispatch_stage4_enrich(self, **kwargs):
        self.stage4_events.append(kwargs)


class _FailingSecureBertClient:
    def extract(self, text: str):  # noqa: ARG002
        raise RuntimeError("securebert unavailable")


def _build_pipeline(article_repo, jobs, iocs, entities, tags, attacks, pipeline_service, *, securebert_client=None):
    normalization = IocNormalizationService()
    return Stage3ExtractPipelineService(
        article_repository=article_repo,
        ingestion_job_repository=jobs,
        ioc_repository=iocs,
        entity_repository=entities,
        article_tag_repository=tags,
        article_attack_repository=attacks,
        ioc_extraction_service=IocExtractionService(normalization_service=normalization),
        ioc_normalization_service=normalization,
        ioc_validation_service=IocValidationService(),
        entity_extraction_service=EntityExtractionService(
            securebert_client=securebert_client or _DefaultSecureBertClient(),
        ),
        article_classification_service=ArticleClassificationService(classifier_client=_DefaultClassifierClient()),
        attack_mapping_service=AttackMappingService(evidence_service=EvidenceExtractionService()),
        result_builder=ExtractionResultBuilder(),
        article_pipeline_service=pipeline_service,
    )


class _DefaultSecureBertClient:
    def extract(self, text: str):  # noqa: ARG002
        return [
            {
                "entity_type": "apt_group",
                "value": "APT29",
                "confidence": 0.91,
                "extraction_model": "SecureBERT-2.0",
            }
        ]


class _DefaultClassifierClient:
    def classify(self, text: str):  # noqa: ARG002
        return [
            {"label": "Phishing", "score": 0.81, "classification_model": "mDeBERTa-v3-base-xnli"},
            {"label": "Vulnerability", "score": 0.72, "classification_model": "mDeBERTa-v3-base-xnli"},
        ]


def _request(article_id: UUID, source_id: UUID, artifact_id: UUID, cleaned_content: str) -> Stage3ExtractRequest:
    return Stage3ExtractRequest(
        article_id=article_id,
        source_id=source_id,
        artifact_id=artifact_id,
        canonical_url="https://example.com/incident",
        content_hash="abc123",
        language="en",
        word_count=220,
        paragraph_count=4,
        is_probably_truncated=False,
        usability_decision="usable",
        cleaned_content=cleaned_content,
        content_kind="html_article",
        cleaner_provenance={"cleaner_used": "trafilatura"},
    )


def test_stage3_pipeline_usable_dispatches_stage4_rich_payload() -> None:
    article_id = uuid4()
    source_id = uuid4()
    artifact_id = uuid4()
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/incident",
        content_hash="abc123",
        cleaned_content="",
        language="en",
        word_count=220,
        paragraph_count=4,
        status="cleaned",
        usability_decision="usable",
        cleaner_provenance={"cleaner_used": "trafilatura"},
        updated_at=datetime.now(UTC),
    )

    article_repo = _FakeArticleRepository(article)
    jobs = _FakeIngestionJobRepository()
    iocs = _MemoryRepo()
    entities = _MemoryRepo()
    tags = _MemoryRepo()
    attacks = _MemoryRepo()
    entities.bulk_upsert(
        article_id=article_id,
        records=[
            {
                "entity_type": "apt_group",
                "value": "APT29",
                "confidence": 0.91,
                "extraction_model": "SecureBERT-2.0",
            }
        ],
    )
    tags.bulk_upsert(
        article_id=article_id,
        records=[
            {
                "label": "Phishing",
                "score": 0.81,
                "classification_model": "mDeBERTa-v3-base-xnli",
            }
        ],
    )
    pipeline = _FakeArticlePipelineService()
    service = _build_pipeline(article_repo, jobs, iocs, entities, tags, attacks, pipeline)

    cleaned = (
        "APT29 launched phishing and used powershell in operations. "
        "Observed IOC: hxxps://evil[.]example/path and CVE-2026-9999 in exploit chain."
    )
    result = service.run(_request(article_id, source_id, artifact_id, cleaned))

    assert result.status == "extracted"
    assert result.dispatched_to_stage4 is True
    assert result.ioc_count >= 2
    assert result.entity_count >= 1
    assert result.tag_count >= 1
    assert result.attack_count >= 1
    assert len(pipeline.stage4_events) == 1
    payload = pipeline.stage4_events[0]
    assert payload["article_id"] == str(article_id)
    assert payload["source_id"] == str(source_id)
    assert "iocs" in payload and payload["iocs"]
    assert "attack_techniques" in payload and payload["attack_techniques"]
    assert "CVE-2026-9999" in payload["cve_candidates"]

    job = next(iter(jobs.jobs.values()))
    assert job.status == "completed"
    assert job.articles_fetched == 1
    assert job.articles_processed == 1
    assert job.articles_failed == 0


def test_stage3_pipeline_securebert_failure_continues() -> None:
    article_id = uuid4()
    source_id = uuid4()
    artifact_id = uuid4()
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/incident-2",
        content_hash="def456",
        cleaned_content="",
        language="en",
        word_count=180,
        paragraph_count=3,
        status="cleaned",
        usability_decision="usable",
        cleaner_provenance={},
        updated_at=datetime.now(UTC),
    )

    article_repo = _FakeArticleRepository(article)
    jobs = _FakeIngestionJobRepository()
    iocs = _MemoryRepo()
    entities = _MemoryRepo()
    tags = _MemoryRepo()
    attacks = _MemoryRepo()
    pipeline = _FakeArticlePipelineService()
    service = _build_pipeline(
        article_repo,
        jobs,
        iocs,
        entities,
        tags,
        attacks,
        pipeline,
        securebert_client=_FailingSecureBertClient(),
    )

    cleaned = "Ransomware operators used cmd.exe and credential dump scripts. CVE-2026-8888 mentioned."
    result = service.run(_request(article_id, source_id, artifact_id, cleaned))

    assert result.status == "extracted"
    assert result.entity_count == 0
    assert result.ioc_count >= 1
    assert result.dispatched_to_stage4 is True
    assert len(pipeline.stage4_events) == 1


def test_stage3_pipeline_idempotent_terminal_skip() -> None:
    article_id = uuid4()
    source_id = uuid4()
    artifact_id = uuid4()
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/already",
        content_hash="hash",
        cleaned_content="existing text",
        language="en",
        word_count=200,
        paragraph_count=3,
        status="extracted",
        usability_decision="usable",
        cleaner_provenance={},
        updated_at=datetime.now(UTC),
    )

    article_repo = _FakeArticleRepository(article)
    jobs = _FakeIngestionJobRepository()
    iocs = _MemoryRepo()
    entities = _MemoryRepo()
    tags = _MemoryRepo()
    attacks = _MemoryRepo()
    entities.bulk_upsert(
        article_id=article_id,
        records=[
            {
                "entity_type": "apt_group",
                "value": "APT29",
                "confidence": 0.91,
                "extraction_model": "SecureBERT-2.0",
            }
        ],
    )
    tags.bulk_upsert(
        article_id=article_id,
        records=[
            {
                "label": "Phishing",
                "score": 0.81,
                "classification_model": "mDeBERTa-v3-base-xnli",
            }
        ],
    )
    pipeline = _FakeArticlePipelineService()
    service = _build_pipeline(article_repo, jobs, iocs, entities, tags, attacks, pipeline)

    result = service.run(_request(article_id, source_id, artifact_id, "ignored"))
    assert result.skip_reason == "already_terminal"
    assert result.dispatched_to_stage4 is False
    assert len(pipeline.stage4_events) == 0


def test_stage3_pipeline_terminal_article_backfills_missing_ml_outputs() -> None:
    article_id = uuid4()
    source_id = uuid4()
    artifact_id = uuid4()
    article = SimpleNamespace(
        id=article_id,
        source_id=source_id,
        canonical_url="https://example.com/backfill",
        content_hash="hash2",
        cleaned_content="existing text",
        language="en",
        word_count=180,
        paragraph_count=3,
        status="embedded",
        usability_decision="usable",
        cleaner_provenance={},
        updated_at=datetime.now(UTC),
    )

    article_repo = _FakeArticleRepository(article)
    jobs = _FakeIngestionJobRepository()
    iocs = _MemoryRepo()
    entities = _MemoryRepo()
    tags = _MemoryRepo()
    attacks = _MemoryRepo()
    pipeline = _FakeArticlePipelineService()
    service = _build_pipeline(article_repo, jobs, iocs, entities, tags, attacks, pipeline)

    cleaned = "APT29 used phishing to distribute malware payloads."
    result = service.run(_request(article_id, source_id, artifact_id, cleaned))

    assert result.skip_reason is None
    assert result.entity_count >= 1
    assert result.tag_count >= 1
    assert result.dispatched_to_stage4 is False
    assert len(pipeline.stage4_events) == 0
