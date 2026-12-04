from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import fnmatch
from types import SimpleNamespace
from uuid import UUID, uuid4

from app.slices.scoring.engine import ArchitectureAssetEvidence, ScoringInput
from app.slices.scoring.repository import ScoringContext
from app.slices.scoring.service import ScoringService


@dataclass
class _FakeRedis:
    store: dict[str, str]
    deleted_keys: list[str]

    def get(self, key: str):
        return self.store.get(key)

    def setex(self, key: str, ttl: int, value: str):  # noqa: ARG002
        self.store[key] = value

    def delete(self, *keys: str):
        for key in keys:
            self.deleted_keys.append(key)
            with suppress(KeyError):
                del self.store[key]

    def scan_iter(self, *, match: str, count: int = 200):  # noqa: ARG002
        for key in list(self.store.keys()):
            if fnmatch.fnmatch(key, match):
                yield key


class _FakeScoringRepository:
    def __init__(self, *, article_ids: list[UUID], user_id: UUID) -> None:
        self.article_ids = article_ids
        self.user_id = user_id
        self.score = None
        self.matches = []
        self.upsert_calls = 0
        self.article_updated_at = datetime.now(UTC)
        self.profile_created_at = datetime.now(UTC) - timedelta(hours=1)
        self._score_by_article: dict[UUID, SimpleNamespace] = {}

    def list_scores(self, *, user_id: UUID, page: int, page_size: int, severity_label: str | None):  # noqa: ARG002
        rows = [row for row in self._score_by_article.values()]
        return rows[:page_size], len(rows)

    def get_score(self, *, article_id: UUID, user_id: UUID):  # noqa: ARG002
        return self._score_by_article.get(article_id)

    def get_matches_for_score(self, *, score_id: UUID):  # noqa: ARG002
        return self.matches

    def get_freshness_dependencies(self, *, article_id: UUID, user_id: UUID):  # noqa: ARG002
        return self.article_updated_at, self.profile_created_at

    def severity_distribution(self, *, user_id: UUID):  # noqa: ARG002
        return {"critical": 0, "high": 1, "medium": 0, "low": 0}

    def list_scorable_article_ids(self, *, statuses: tuple[str, ...], offset: int = 0, limit: int = 50):  # noqa: ARG002
        return self.article_ids[offset : offset + limit]

    def build_scoring_context(self, *, article_id: UUID, user_id: UUID):
        if article_id not in self.article_ids:
            return None
        payload = ScoringInput(
            article_id=article_id,
            user_id=user_id,
            article_text="Active exploitation against acme api gateway in dmz over https.",
            article_point_id="pt-1",
            source_trust_level="high",
            cves=[],
            iocs=[],
            attack_techniques=[],
            assets=[
                ArchitectureAssetEvidence(
                    asset_id=uuid4(),
                    zone_name="edge",
                    zone_type="dmz",
                    asset_name="api-gateway",
                    asset_type="api_gateway",
                    vendor="acme",
                    product="acme gateway",
                    cpe=None,
                    criticality="critical",
                    services=["https"],
                )
            ],
            zone_names=["edge"],
            zone_types=["dmz"],
            semantic_similarity=0.6,
        )
        return ScoringContext(
            payload=payload,
            article_updated_at=self.article_updated_at,
            profile_created_at=self.profile_created_at,
        )

    def upsert_score(
        self,
        *,
        article_id: UUID,
        user_id: UUID,
        relevance_score: float,
        risk_score: float,
        severity_label: str,
        score_explanation: str,
        score_breakdown: dict,
        matches: list[dict],
    ):
        self.upsert_calls += 1
        now = datetime.now(UTC)
        score = SimpleNamespace(
            id=uuid4(),
            article_id=article_id,
            user_id=user_id,
            relevance_score=relevance_score,
            risk_score=risk_score,
            severity_label=severity_label,
            score_explanation=score_explanation,
            score_breakdown=score_breakdown,
            computed_at=now,
        )
        self._score_by_article[article_id] = score
        self.matches = [
            SimpleNamespace(
                id=uuid4(),
                score_id=score.id,
                asset_id=row.get("asset_id"),
                zone_name=row.get("zone_name"),
                asset_name=row.get("asset_name"),
                match_type=row["match_type"],
                confidence=row["confidence"],
                matched_text=row.get("matched_text"),
            )
            for row in matches
        ]
        return score


def test_service_compute_and_cache_roundtrip(monkeypatch) -> None:
    user_id = uuid4()
    article_id = uuid4()
    repository = _FakeScoringRepository(article_ids=[article_id], user_id=user_id)
    fake_redis = _FakeRedis(store={}, deleted_keys=[])
    monkeypatch.setattr("app.slices.scoring.service.redis_client", fake_redis)

    service = ScoringService(repository)
    first = service.get_score_detail(article_id=article_id, user_id=user_id)
    second = service.get_score_detail(article_id=article_id, user_id=user_id)

    assert repository.upsert_calls == 1
    assert first["score"]["article_id"] == article_id
    assert UUID(second["score"]["article_id"]) == article_id
    assert fake_redis.store


def test_service_recomputes_when_stale(monkeypatch) -> None:
    user_id = uuid4()
    article_id = uuid4()
    repository = _FakeScoringRepository(article_ids=[article_id], user_id=user_id)
    fake_redis = _FakeRedis(store={}, deleted_keys=[])
    monkeypatch.setattr("app.slices.scoring.service.redis_client", fake_redis)

    service = ScoringService(repository)
    _ = service.get_score_detail(article_id=article_id, user_id=user_id)
    first_computed_at = repository._score_by_article[article_id].computed_at
    repository.article_updated_at = first_computed_at + timedelta(minutes=1)
    _ = service.get_score_detail(article_id=article_id, user_id=user_id, refresh=False)

    assert repository.upsert_calls == 2


def test_service_recalculate_user_scores_batches_and_invalidates_cache(monkeypatch) -> None:
    user_id = uuid4()
    article_ids = [uuid4(), uuid4(), uuid4()]
    repository = _FakeScoringRepository(article_ids=article_ids, user_id=user_id)
    fake_redis = _FakeRedis(
        store={
            f"cache:scores:{article_ids[0]}:{user_id}": "{}",
            f"cache:scores:{article_ids[1]}:{user_id}": "{}",
        },
        deleted_keys=[],
    )
    monkeypatch.setattr("app.slices.scoring.service.redis_client", fake_redis)

    service = ScoringService(repository)
    result = service.recalculate_user_scores(user_id=user_id, batch_size=2)

    assert result["processed"] == 3
    assert result["success"] == 3
    assert result["failed"] == 0
    assert len(fake_redis.deleted_keys) >= 2
