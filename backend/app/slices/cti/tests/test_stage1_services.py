from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest

from app.slices.cti.constants import CONTENT_KIND_RSS_SUMMARY, REJECTION_ANTI_BOT
from app.slices.cti.exceptions import InvalidApiSubtypeError
from app.slices.cti.services.fetch.api_fetch_service import ApiFetchService
from app.slices.cti.services.fetch.article_page_fetch_service import ArticlePageFetchService
from app.slices.cti.services.fetch.feed_fetch_service import FeedFetchService
from app.slices.cti.services.fetch.source_scheduler_service import SourceSchedulerService
from app.slices.cti.services.fetch.url_normalization_service import normalize_url
from app.slices.cti.services.orchestration.retry_policy_service import is_transient_exception, run_with_retry


class FakeHealthService:
    def __init__(self, *, open_circuit: bool = False) -> None:
        self.open_circuit = open_circuit

    def is_circuit_open(self, source_id: str, *, now=None) -> bool:  # noqa: ARG002
        return self.open_circuit


def test_normalize_url_removes_tracking_and_fragment() -> None:
    raw = "https://Example.com/news/article/?utm_source=rss&b=2&a=1#section"
    assert normalize_url(raw) == "https://example.com/news/article?a=1&b=2"


def test_source_scheduler_skips_circuit_open() -> None:
    scheduler = SourceSchedulerService(FakeHealthService(open_circuit=True))
    scheduler._is_source_locked = lambda source_id: False  # type: ignore[method-assign]

    source = SimpleNamespace(
        id="abc",
        is_active=True,
        last_fetched_at=datetime.now(UTC) - timedelta(hours=2),
        fetch_interval=3600,
    )
    decision = scheduler.check_source(source, now=datetime.now(UTC))
    assert decision.eligible is False
    assert decision.reason == "circuit_open"


def test_source_scheduler_accepts_due_healthy_unlocked() -> None:
    scheduler = SourceSchedulerService(FakeHealthService(open_circuit=False))
    scheduler._is_source_locked = lambda source_id: False  # type: ignore[method-assign]

    source = SimpleNamespace(
        id="xyz",
        is_active=True,
        last_fetched_at=datetime.now(UTC) - timedelta(hours=2),
        fetch_interval=3600,
    )
    decision = scheduler.check_source(source, now=datetime.now(UTC))
    assert decision.eligible is True
    assert decision.reason is None


def test_is_transient_exception_http_503() -> None:
    request = httpx.Request("GET", "https://example.com")
    response = httpx.Response(503, request=request)
    exc = httpx.HTTPStatusError("server error", request=request, response=response)
    assert is_transient_exception(exc) is True


def test_run_with_retry_retries_transient(monkeypatch) -> None:
    calls = {"count": 0}
    monkeypatch.setattr("time.sleep", lambda _: None)

    def action():
        calls["count"] += 1
        if calls["count"] == 1:
            raise httpx.ReadTimeout("timeout")
        return "ok"

    assert run_with_retry(action) == "ok"
    assert calls["count"] == 2


class _DummyKevClient:
    def fetch(self, url: str):  # noqa: ARG002
        return 200, {"vulnerabilities": [{"cveID": "CVE-2026-0001", "shortDescription": "desc"}]}


class _DummyEpssClient:
    def fetch(self, url: str):  # noqa: ARG002
        return 200, {"data": [{"cve": "CVE-2026-0002"}]}


def test_api_fetch_routes_by_explicit_subtype() -> None:
    service = ApiFetchService(_DummyKevClient(), _DummyEpssClient())
    kev_source = SimpleNamespace(source_type="api", api_subtype="kev", url="https://kev.local", name="kev-source")
    epss_source = SimpleNamespace(source_type="api", api_subtype="epss", url="https://epss.local", name="epss-source")
    assert service.fetch_source(kev_source)[0].source_item_id == "kev:CVE-2026-0001"
    assert service.fetch_source(epss_source)[0].source_item_id == "epss:CVE-2026-0002"


def test_api_fetch_rejects_missing_subtype() -> None:
    service = ApiFetchService(_DummyKevClient(), _DummyEpssClient())
    bad_source = SimpleNamespace(source_type="api", api_subtype=None, url="https://api.local", name="broken")
    with pytest.raises(InvalidApiSubtypeError):
        service.fetch_source(bad_source)


class _DummyArticleClient:
    def __init__(self, *, status_code: int, html: str, headers: dict[str, str] | None = None, final_url: str = "https://final.local"):
        self.status_code = status_code
        self.html = html
        self.headers = headers or {"content-type": "text/html"}
        self.final_url = final_url

    def fetch(self, url: str):  # noqa: ARG002
        return self.status_code, self.html, self.headers, self.final_url


def test_article_page_fetch_allows_editorial_with_login_words() -> None:
    html = "<html><body><nav>Sign in</nav><article>" + ("threat " * 120) + "</article></body></html>"
    service = ArticlePageFetchService(_DummyArticleClient(status_code=200, html=html))

    ok, payload = service.fetch_page("https://example.com/article")

    assert ok is True
    assert payload["http_status"] == 200
    assert payload["content_type"] == "text/html"


def test_article_page_fetch_rejects_403_gate() -> None:
    html = "<html><body>Access denied. Verify you are human.</body></html>"
    service = ArticlePageFetchService(_DummyArticleClient(status_code=403, html=html))

    ok, payload = service.fetch_page("https://example.com/article")

    assert ok is False
    assert payload["rejection_reason"] == REJECTION_ANTI_BOT
    assert payload["detector"] == "status_code"


class _DummyRssClient:
    def __init__(self, entries):
        self._entries = entries

    def fetch(self, url: str):  # noqa: ARG002
        return SimpleNamespace(entries=self._entries)


class _DummyPageFetchService:
    def __init__(self, *, ok: bool, payload: dict):
        self.ok = ok
        self.payload = payload

    def fetch_page(self, url: str):  # noqa: ARG002
        return self.ok, self.payload


def test_feed_fetch_falls_back_to_summary_when_antibot_blocks_page() -> None:
    summary = " ".join(["indicator"] * 55)
    entry = SimpleNamespace(
        id="item-1",
        title="Blocked article",
        link="https://example.com/blocked",
        summary=summary,
        published_parsed=None,
    )
    rss_client = _DummyRssClient([entry])
    page_fetch = _DummyPageFetchService(
        ok=False,
        payload={"rejection_reason": REJECTION_ANTI_BOT, "http_status": 403, "detector": "status_code"},
    )
    service = FeedFetchService(rss_client, page_fetch)

    candidates = service.fetch_source(SimpleNamespace(url="https://example.com/feed"))

    assert len(candidates) == 1
    candidate = candidates[0]
    assert candidate.fetch_status == "success"
    assert candidate.dispatch_to_stage2 is True
    assert candidate.rejection_reason is None
    assert candidate.content_type == CONTENT_KIND_RSS_SUMMARY
    assert candidate.raw_content == summary
    assert "summary_fallback=true" in (candidate.error_message or "")


def test_feed_fetch_keeps_rejection_when_summary_too_short() -> None:
    summary = " ".join(["indicator"] * 8)
    entry = SimpleNamespace(
        id="item-2",
        title="Blocked short summary",
        link="https://example.com/short",
        summary=summary,
        published_parsed=None,
    )
    rss_client = _DummyRssClient([entry])
    page_fetch = _DummyPageFetchService(
        ok=False,
        payload={"rejection_reason": REJECTION_ANTI_BOT, "http_status": 403, "detector": "status_code"},
    )
    service = FeedFetchService(rss_client, page_fetch)

    candidates = service.fetch_source(SimpleNamespace(url="https://example.com/feed"))

    assert len(candidates) == 1
    candidate = candidates[0]
    assert candidate.fetch_status == "rejected"
    assert candidate.dispatch_to_stage2 is False
    assert candidate.rejection_reason == REJECTION_ANTI_BOT
