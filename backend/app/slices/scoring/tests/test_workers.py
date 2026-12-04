from __future__ import annotations

from contextlib import contextmanager
from uuid import uuid4

from app.slices.scoring import workers


def test_recalculate_all_scores_fans_out_one_message_per_profiled_user(monkeypatch) -> None:
    user_ids = [uuid4(), uuid4()]
    sent: list[tuple[str, str]] = []

    @contextmanager
    def _fake_service_context():
        fake_repository = type(
            "Repo",
            (),
            {"list_profiled_user_ids": lambda self: user_ids},
        )()
        yield object(), fake_repository

    def _fake_send(*, user_id: str, trigger: str) -> None:
        sent.append((user_id, trigger))

    monkeypatch.setattr(workers, "_service_context", _fake_service_context)
    monkeypatch.setattr(workers.recalculate_user_scores, "send", _fake_send)

    workers.recalculate_all_scores(trigger="unit-test")

    assert len(sent) == 2
    assert sent[0][1] == "unit-test:fanout"


def test_recalculate_user_scores_actor_calls_service(monkeypatch) -> None:
    user_id = uuid4()
    calls: list[str] = []

    class _FakeService:
        def recalculate_user_scores(self, *, user_id, batch_size):  # noqa: ANN001
            calls.append(f"{user_id}:{batch_size}")
            return {"processed": 1, "success": 1, "failed": 0}

    @contextmanager
    def _fake_service_context():
        yield _FakeService(), object()

    monkeypatch.setattr(workers, "_service_context", _fake_service_context)

    workers.recalculate_user_scores(user_id=str(user_id), trigger="unit-test")

    assert len(calls) == 1
    assert str(user_id) in calls[0]


def test_score_article_for_profiled_users_isolates_errors(monkeypatch) -> None:
    user_ids = [uuid4(), uuid4(), uuid4()]
    article_id = uuid4()
    called: list[str] = []

    class _FakeService:
        def compute_and_persist(self, *, article_id, user_id):  # noqa: ANN001
            called.append(str(user_id))
            if user_id == user_ids[1]:
                raise RuntimeError("boom")

    @contextmanager
    def _fake_service_context():
        fake_repository = type(
            "Repo",
            (),
            {"list_profiled_user_ids": lambda self: user_ids},
        )()
        yield _FakeService(), fake_repository

    monkeypatch.setattr(workers, "_service_context", _fake_service_context)

    workers.score_article_for_profiled_users(article_id=str(article_id), trigger="unit-test")

    assert len(called) == 3
