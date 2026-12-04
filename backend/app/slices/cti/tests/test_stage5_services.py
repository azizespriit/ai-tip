from __future__ import annotations

from app.slices.cti.enums import Stage5Decision
from app.slices.cti.services.embed import (
    EmbeddingRetryService,
    EmbeddingTextBuilderService,
    QdrantPayloadBuilderService,
    QdrantUpsertService,
    RetryableEmbeddingError,
    Stage5EligibilityService,
    TerminalEmbeddingError,
)


# ---------------------------------------------------------------------------
# EmbeddingTextBuilderService
# ---------------------------------------------------------------------------


def test_text_builder_deterministic_hash() -> None:
    svc = EmbeddingTextBuilderService(max_chars=6000, text_version="v1")
    r1 = svc.build(title="Report", summary=None, cleaned_content="body text", analysis_text=None)
    r2 = svc.build(title="Report", summary=None, cleaned_content="body text", analysis_text=None)
    assert r1.text_hash == r2.text_hash
    assert r1.text == r2.text


def test_text_builder_includes_cti_signals() -> None:
    svc = EmbeddingTextBuilderService(max_chars=6000, text_version="v1")
    result = svc.build(
        title="APT Report",
        summary="Summary line",
        cleaned_content="Detailed content about the threat.",
        analysis_text=None,
        tags=[{"label": "Ransomware", "score": 0.9}],
        cves=[{"cve_id": "CVE-2024-1234", "cvss_severity": "high"}],
        attack_techniques=[{"technique_id": "T1059", "technique_name": "Command Interpreter"}],
        entities=[{"entity_type": "threat_actor", "value": "APT28"}],
    )
    assert "CVE-2024-1234" in result.text
    assert "T1059" in result.text
    assert "APT28" in result.text
    assert "Ransomware" in result.text
    assert "title" in result.sections_included
    assert "tags" in result.sections_included
    assert "cves" in result.sections_included


def test_text_builder_raises_on_empty_content() -> None:
    svc = EmbeddingTextBuilderService(max_chars=6000, text_version="v1")
    try:
        svc.build(title="T", summary=None, cleaned_content="", analysis_text=None)
    except TerminalEmbeddingError:
        pass
    else:
        raise AssertionError("expected TerminalEmbeddingError")


# ---------------------------------------------------------------------------
# QdrantPayloadBuilderService
# ---------------------------------------------------------------------------


def test_payload_builder_rich_fields() -> None:
    article = type(
        "ArticleStub",
        (),
        {
            "id": "a1",
            "title": "Threat report",
            "canonical_url": "https://example.com/t",
            "published_at": None,
            "language": "en",
            "word_count": 200,
            "quality_composite_score": 0.8,
        },
    )()
    payload = QdrantPayloadBuilderService().build(
        article=article,
        source_name="BleepingComputer",
        source_type="rss",
        enrichment_status="full",
        tags=[{"label": "Ransomware", "score": 0.6}, {"label": "Malware", "score": 0.9}],
        iocs=[{"ioc_type": "ipv4"}, {"ioc_type": "cve"}, {"ioc_type": "ipv4"}],
        entities=[{"entity_type": "threat_actor", "value": "APT28"}],
        attack_techniques=[{"technique_id": "T1059", "technique_name": "Command Interpreter"}],
        cves=[{"cve_id": "CVE-2024-1234", "cvss_base_score": 9.8, "cvss_severity": "critical", "in_kev": True}],
        embedding_model="BAAI/bge-m3",
        embedding_text_version="v1",
    )
    assert payload["article_id"] == "a1"
    assert payload["source"] == "BleepingComputer"
    assert payload["source_type"] == "rss"
    assert payload["tags"] == ["Malware", "Ransomware"]
    assert payload["ioc_types"] == ["cve", "ipv4"]
    assert payload["cve_ids"] == ["CVE-2024-1234"]
    assert payload["cve_count"] == 1
    assert payload["max_cvss_score"] == 9.8
    assert payload["has_kev_cve"] is True
    assert payload["attack_technique_ids"] == ["T1059"]
    assert payload["threat_actors"] == ["APT28"]
    assert payload["embedding_model"] == "BAAI/bge-m3"
    assert payload["enrichment_status"] == "full"


# ---------------------------------------------------------------------------
# Stage5EligibilityService
# ---------------------------------------------------------------------------


def test_eligibility_embedded_returns_skip_when_hash_matches() -> None:
    svc = Stage5EligibilityService(text_version="v1")
    article = type("A", (), {
        "status": "embedded",
        "cleaned_content": "content",
        "embedding_text_hash": "abc123",
        "embedding_text_version": "v1",
    })()
    decision = svc.evaluate(
        article=article,
        embedding_text_hash="abc123",
        enrichment_status="full",
    )
    assert decision == Stage5Decision.SKIPPED_ALREADY_INDEXED


def test_eligibility_returns_reindex_when_hash_differs() -> None:
    svc = Stage5EligibilityService(text_version="v1")
    article = type("A", (), {
        "status": "embedded",
        "cleaned_content": "content",
        "embedding_text_hash": "old_hash",
        "embedding_text_version": "v1",
    })()
    decision = svc.evaluate(
        article=article,
        embedding_text_hash="new_hash",
        enrichment_status="full",
    )
    assert decision == Stage5Decision.REINDEX


def test_eligibility_force_overrides() -> None:
    svc = Stage5EligibilityService(text_version="v1")
    article = type("A", (), {
        "status": "embedded",
        "cleaned_content": "content",
        "embedding_text_hash": "abc123",
        "embedding_text_version": "v1",
    })()
    decision = svc.evaluate(
        article=article,
        embedding_text_hash="abc123",
        enrichment_status="full",
        force_reembed=True,
    )
    assert decision == Stage5Decision.EMBEDDED


def test_eligibility_not_eligible_status() -> None:
    svc = Stage5EligibilityService(text_version="v1")
    article = type("A", (), {
        "status": "raw",
        "cleaned_content": "content",
    })()
    decision = svc.evaluate(
        article=article,
        embedding_text_hash="xxx",
        enrichment_status="full",
    )
    assert decision == Stage5Decision.SKIPPED_NOT_ELIGIBLE


# ---------------------------------------------------------------------------
# EmbeddingRetryService
# ---------------------------------------------------------------------------


def test_retry_service_retries_retryable(monkeypatch) -> None:
    monkeypatch.setattr("time.sleep", lambda *_args, **_kwargs: None)
    attempts = {"count": 0}

    def _action() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RetryableEmbeddingError("temporary")
        return "ok"

    result = EmbeddingRetryService(max_attempts=3, base_seconds=0.1, max_seconds=0.1).run(_action)
    assert result == "ok"
    assert attempts["count"] == 3


def test_retry_service_does_not_retry_terminal(monkeypatch) -> None:
    monkeypatch.setattr("time.sleep", lambda *_args, **_kwargs: None)
    attempts = {"count": 0}

    def _action() -> None:
        attempts["count"] += 1
        raise TerminalEmbeddingError("terminal")

    try:
        EmbeddingRetryService(max_attempts=3, base_seconds=0.1, max_seconds=0.1).run(_action)
    except TerminalEmbeddingError:
        pass
    else:
        raise AssertionError("expected TerminalEmbeddingError")

    assert attempts["count"] == 1


# ---------------------------------------------------------------------------
# QdrantUpsertService
# ---------------------------------------------------------------------------


def test_qdrant_upsert_service_uses_deterministic_article_id() -> None:
    calls = {"upsert": 0, "last_point_id": None}

    class _FakeQdrantClient:
        def upsert_point(self, *, collection_name: str, point_id: str, vector: list[float], payload: dict):  # noqa: ARG002
            calls["upsert"] += 1
            calls["last_point_id"] = point_id

    service = QdrantUpsertService(qdrant_client=_FakeQdrantClient())
    point_id = service.upsert(
        article_id="abc-123",
        vector=[0.1, 0.2],
        payload={"article_id": "abc-123"},
    )
    assert point_id == "abc-123"
    assert calls["upsert"] == 1
    assert calls["last_point_id"] == "abc-123"
