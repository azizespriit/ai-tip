from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest

from app.core.config import settings
from app.main import app
from app.slices.auth.routers.dependencies import get_current_user
from app.slices.scoring.dependencies import get_scoring_service


class _FakeScoringService:
    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.default_article_id = uuid4()
        self.default_user_id = uuid4()

    def _detail_payload(self, *, article_id: UUID, user_id: UUID) -> dict:
        score_id = uuid4()
        return {
            "score": {
                "id": score_id,
                "article_id": article_id,
                "user_id": user_id,
                "relevance_score": 78.0,
                "risk_score": 64.0,
                "severity_label": "high",
                "score_explanation": "Deterministic explanation",
                "score_breakdown": {"severity": {"label": "high"}},
                "computed_at": datetime.now(UTC).isoformat(),
            },
            "matches": [
                {
                    "id": uuid4(),
                    "score_id": score_id,
                    "asset_id": uuid4(),
                    "zone_name": "dmz",
                    "asset_name": "api-gateway",
                    "match_type": "service",
                    "confidence": 0.6,
                    "matched_text": "https",
                }
            ],
        }

    def list_scores(self, *, user_id: UUID, page: int, page_size: int, severity_label: str | None):
        self.calls.append({"fn": "list_scores", "user_id": user_id})
        payload = self._detail_payload(article_id=self.default_article_id, user_id=user_id)["score"]
        return {"items": [payload], "total": 1, "page": page, "page_size": page_size, "pages": 1}

    def get_score_detail(self, *, article_id: UUID, user_id: UUID, refresh: bool = False):
        self.calls.append({"fn": "get_score_detail", "user_id": user_id, "article_id": article_id, "refresh": refresh})
        return self._detail_payload(article_id=article_id, user_id=user_id)

    def get_batch_scores(self, *, article_ids: list[UUID], user_id: UUID, refresh: bool = False):
        self.calls.append({"fn": "get_batch_scores", "user_id": user_id, "article_ids": article_ids, "refresh": refresh})
        items = [self._detail_payload(article_id=article_id, user_id=user_id) for article_id in article_ids]
        return {
            "requested": len(article_ids),
            "returned": len(items),
            "missing_article_ids": [],
            "items": items,
        }

    def get_explanation(self, *, article_id: UUID, user_id: UUID, refresh: bool = False):
        self.calls.append({"fn": "get_explanation", "user_id": user_id, "article_id": article_id, "refresh": refresh})
        detail = self._detail_payload(article_id=article_id, user_id=user_id)
        score = detail["score"]
        return {
            "article_id": score["article_id"],
            "user_id": score["user_id"],
            "relevance_score": score["relevance_score"],
            "risk_score": score["risk_score"],
            "severity_label": score["severity_label"],
            "computed_at": score["computed_at"],
            "score_explanation": score["score_explanation"],
            "score_breakdown": score["score_breakdown"],
            "architecture_matches": detail["matches"],
        }

    def get_distribution(self, *, user_id: UUID):
        self.calls.append({"fn": "get_distribution", "user_id": user_id})
        return {"critical": 1, "high": 2, "medium": 3, "low": 4}


@pytest.fixture(autouse=True)
def _disable_chatbot_startup_warmup():
    previous = settings.chatbot_enable_startup_warmup
    settings.chatbot_enable_startup_warmup = False
    try:
        yield
    finally:
        settings.chatbot_enable_startup_warmup = previous


@pytest.fixture
def fake_service() -> _FakeScoringService:
    return _FakeScoringService()


@contextmanager
def _client_for_role(*, role: str, user_id: UUID, fake_service: _FakeScoringService):
    async def _current_user_override():
        return SimpleNamespace(id=user_id, role=role)

    app.dependency_overrides[get_current_user] = _current_user_override
    app.dependency_overrides[get_scoring_service] = lambda: fake_service
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def test_scoring_list_uses_current_user_scope(fake_service: _FakeScoringService) -> None:
    user_id = uuid4()
    with _client_for_role(role="analyst", user_id=user_id, fake_service=fake_service) as client:
        response = client.get("/api/v1/scoring/scores")
    assert response.status_code == 200
    assert fake_service.calls[-1]["fn"] == "list_scores"
    assert fake_service.calls[-1]["user_id"] == user_id


def test_non_admin_cannot_override_scope(fake_service: _FakeScoringService) -> None:
    with _client_for_role(role="analyst", user_id=uuid4(), fake_service=fake_service) as client:
        response = client.get(f"/api/v1/scoring/scores?user_id={uuid4()}")
    assert response.status_code == 403
    payload = response.json()
    assert payload["error_code"] == "SCORING_SCOPE_FORBIDDEN"


def test_admin_can_override_scope(fake_service: _FakeScoringService) -> None:
    requested_user_id = uuid4()
    with _client_for_role(role="admin", user_id=uuid4(), fake_service=fake_service) as client:
        response = client.get(f"/api/v1/scoring/scores?user_id={requested_user_id}")
    assert response.status_code == 200
    assert fake_service.calls[-1]["user_id"] == requested_user_id


def test_detail_and_alias_endpoints(fake_service: _FakeScoringService) -> None:
    article_id = uuid4()
    user_id = uuid4()
    with _client_for_role(role="viewer", user_id=user_id, fake_service=fake_service) as client:
        detail = client.get(f"/api/v1/scoring/scores/{article_id}?refresh=true")
        alias = client.get(f"/api/v1/scoring/article/{article_id}")
    assert detail.status_code == 200
    assert alias.status_code == 200
    assert detail.json()["score"]["article_id"] == str(article_id)
    assert alias.json()["score"]["article_id"] == str(article_id)


def test_batch_and_explanation_alias_endpoints(fake_service: _FakeScoringService) -> None:
    article_id = uuid4()
    user_id = uuid4()
    with _client_for_role(role="analyst", user_id=user_id, fake_service=fake_service) as client:
        batch = client.get(f"/api/v1/scoring/batch?article_ids={article_id}")
        explanation = client.get(f"/api/v1/scoring/explanation/{article_id}")
    assert batch.status_code == 200
    assert batch.json()["requested"] == 1
    assert explanation.status_code == 200
    assert explanation.json()["article_id"] == str(article_id)


def test_distribution_endpoint_scoped(fake_service: _FakeScoringService) -> None:
    user_id = uuid4()
    with _client_for_role(role="viewer", user_id=user_id, fake_service=fake_service) as client:
        response = client.get("/api/v1/scoring/distribution")
    assert response.status_code == 200
    assert fake_service.calls[-1]["fn"] == "get_distribution"
    assert fake_service.calls[-1]["user_id"] == user_id


def test_recalculate_endpoint_dispatches_admin_jobs(monkeypatch, fake_service: _FakeScoringService) -> None:
    sent: list[tuple[str, str | None]] = []

    def _send_all(*, trigger: str):
        sent.append(("all", trigger))

    def _send_user(*, user_id: str, trigger: str):
        sent.append((user_id, trigger))

    monkeypatch.setattr("app.slices.scoring.router.recalculate_all_scores.send", _send_all)
    monkeypatch.setattr("app.slices.scoring.router.recalculate_user_scores.send", _send_user)

    with _client_for_role(role="admin", user_id=uuid4(), fake_service=fake_service) as client:
        global_response = client.post("/api/v1/scoring/recalculate")
        target_id = uuid4()
        targeted_response = client.post(f"/api/v1/scoring/recalculate?user_id={target_id}")

    assert global_response.status_code == 202
    assert targeted_response.status_code == 202
    assert sent[0] == ("all", "api_admin_global")
    assert sent[1] == (str(target_id), "api_admin_targeted")
