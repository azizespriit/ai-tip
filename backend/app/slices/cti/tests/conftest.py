from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest

from app.core.config import settings
from app.main import app
from app.slices.auth.routers.dependencies import get_current_user
from app.slices.cti.api.dependencies import (
    get_article_detail_service,
    get_article_query_service,
    get_ingestion_job_query_service,
    get_ingestion_orchestrator,
    get_source_management_service,
)
from app.slices.cti.schemas import IngestionJobResponse, SourceCreateRequest, SourceUpdateRequest


class FakeSourceManagementService:
    def __init__(self) -> None:
        now = datetime.now(UTC)
        self.items: dict[UUID, SimpleNamespace] = {}
        seed_id = uuid4()
        self.items[seed_id] = SimpleNamespace(
            id=seed_id,
            name="The Hacker News",
            source_type="rss",
            api_subtype=None,
            url="https://feeds.feedburner.com/TheHackersNews",
            trust_level="medium",
            fetch_interval=3600,
            is_active=True,
            last_fetched_at=None,
            created_at=now,
            updated_at=now,
        )

    def list_sources(self):
        return list(self.items.values())

    def create_source(self, payload: SourceCreateRequest):
        now = datetime.now(UTC)
        source_id = uuid4()
        item = SimpleNamespace(
            id=source_id,
            name=payload.name,
            source_type=payload.source_type,
            api_subtype=payload.api_subtype,
            url=payload.url,
            trust_level=payload.trust_level,
            fetch_interval=payload.fetch_interval,
            is_active=payload.is_active,
            last_fetched_at=None,
            created_at=now,
            updated_at=now,
        )
        self.items[source_id] = item
        return item

    def update_source(self, source_id: UUID, payload: SourceUpdateRequest):
        source = self.items[source_id]
        for field in ("name", "source_type", "url", "trust_level", "fetch_interval", "is_active"):
            value = getattr(payload, field)
            if value is not None:
                setattr(source, field, value)
        if payload.source_type is not None and payload.source_type != "api":
            source.api_subtype = None
        elif payload.api_subtype is not None:
            source.api_subtype = payload.api_subtype
        source.updated_at = datetime.now(UTC)
        return source

    def delete_source(self, source_id: UUID):
        self.items.pop(source_id, None)


class FakeIngestionOrchestrator:
    def __init__(self) -> None:
        self.due_ids = [uuid4(), uuid4()]

    def get_due_source_ids(self) -> list[UUID]:
        return self.due_ids


class FakeIngestionJobQueryService:
    def __init__(self) -> None:
        now = datetime.now(UTC)
        self.items = [
            IngestionJobResponse(
                id=uuid4(),
                source_id=None,
                status="running",
                job_type="fetch",
                articles_fetched=4,
                articles_processed=3,
                articles_failed=1,
                error_message=None,
                started_at=now,
                completed_at=None,
                created_at=now,
            )
        ]

    def list_jobs(self, *, limit: int = 50, source_id: UUID | None = None):
        scoped = self.items
        if source_id is not None:
            scoped = [item for item in scoped if item.source_id == source_id]
        return scoped[:limit]


class FakeArticleQueryService:
    def list_articles(self, **_kwargs):
        now = datetime.now(UTC)
        return {
            "items": [
                {
                    "id": uuid4(),
                    "source_id": uuid4(),
                    "source_name": "The Hacker News",
                    "source_type": "rss",
                    "source_trust_level": "medium",
                    "title": "Critical ransomware campaign observed",
                    "url": "https://thehackernews.com/example-article",
                    "published_at": now,
                    "status": "raw",
                    "severity_label": None,
                    "risk_score": None,
                    "score_computed_at": None,
                    "ioc_count": 3,
                    "threat_entity_count": 2,
                    "cve_count": 1,
                    "tag_count": 2,
                    "technique_count": 1,
                    "language": "en",
                    "word_count": 1200,
                    "created_at": now,
                    "updated_at": now,
                }
            ],
            "total": 1,
            "page": 1,
            "page_size": 20,
            "pages": 1,
        }


class FakeArticleDetailService:
    def __init__(self) -> None:
        now = datetime.now(UTC)
        self.article_id = uuid4()
        self.payload = {
            "id": self.article_id,
            "source_id": uuid4(),
            "title": "Critical ransomware campaign observed",
            "url": "https://thehackernews.com/example-article",
            "cleaned_content": "This campaign targets exposed edge services. Operators leverage credential theft and lateral movement.",
            "published_at": now,
            "status": "embedded",
            "language": "en",
            "word_count": 1200,
            "tags": [{"label": "ransomware", "score": 0.92, "classification_model": "mdeberta-xnli"}],
            "attack_techniques": [
                {"technique_id": "T1190", "technique_name": "Exploit Public-Facing Application", "matched_keyword": None}
            ],
            "iocs": [
                {
                    "id": uuid4(),
                    "ioc_type": "domain",
                    "value": "malicious.example",
                    "context": None,
                    "extraction_method": "regex",
                    "confidence": 0.87,
                    "is_whitelisted": False,
                    "first_seen_at": now,
                    "last_seen_at": now,
                }
            ],
            "threat_entities": [
                {
                    "id": uuid4(),
                    "entity_type": "malware",
                    "value": "Black Basta",
                    "confidence": 0.88,
                    "extraction_model": "SecureBERT-2.0",
                    "model_version": None,
                }
            ],
            "cves": [],
            "created_at": now,
            "updated_at": now,
        }
        self.summary = {
            "article_id": self.article_id,
            "summary": "Operators exploited exposed services to establish foothold and move laterally.",
            "model_name": "extractive-summary-v1",
            "generated_at": now,
        }

    def get_article_detail(self, *, article_id: UUID):
        if article_id != self.article_id:
            return None
        return self.payload

    def get_article_summary(self, *, article_id: UUID):
        if article_id != self.article_id:
            return None
        return self.summary


@pytest.fixture(autouse=True)
def _disable_chatbot_startup_warmup():
    previous = settings.chatbot_enable_startup_warmup
    settings.chatbot_enable_startup_warmup = False
    try:
        yield
    finally:
        settings.chatbot_enable_startup_warmup = previous


@pytest.fixture
def fake_source_management_service() -> FakeSourceManagementService:
    return FakeSourceManagementService()


@pytest.fixture
def fake_ingestion_orchestrator() -> FakeIngestionOrchestrator:
    return FakeIngestionOrchestrator()


@pytest.fixture
def fake_ingestion_job_query_service() -> FakeIngestionJobQueryService:
    return FakeIngestionJobQueryService()


@pytest.fixture
def fake_article_query_service() -> FakeArticleQueryService:
    return FakeArticleQueryService()


@pytest.fixture
def fake_article_detail_service() -> FakeArticleDetailService:
    return FakeArticleDetailService()


@pytest.fixture
def client(
    fake_source_management_service: FakeSourceManagementService,
    fake_ingestion_orchestrator: FakeIngestionOrchestrator,
    fake_ingestion_job_query_service: FakeIngestionJobQueryService,
    fake_article_query_service: FakeArticleQueryService,
    fake_article_detail_service: FakeArticleDetailService,
):
    async def _current_user_override():
        return SimpleNamespace(id=uuid4(), role="admin")

    app.dependency_overrides[get_current_user] = _current_user_override
    app.dependency_overrides[get_source_management_service] = lambda: fake_source_management_service
    app.dependency_overrides[get_ingestion_orchestrator] = lambda: fake_ingestion_orchestrator
    app.dependency_overrides[get_ingestion_job_query_service] = lambda: fake_ingestion_job_query_service
    app.dependency_overrides[get_article_query_service] = lambda: fake_article_query_service
    app.dependency_overrides[get_article_detail_service] = lambda: fake_article_detail_service

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
