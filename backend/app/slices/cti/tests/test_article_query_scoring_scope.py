from __future__ import annotations

from uuid import uuid4

from app.slices.cti.services.query.article_query_service import ArticleQueryService


class _CountResult:
    def __init__(self, value: int) -> None:
        self.value = value

    def scalar_one(self) -> int:
        return self.value


class _RowsResult:
    def __init__(self, rows: list[dict]) -> None:
        self.rows = rows

    def mappings(self):
        return self

    def all(self):
        return self.rows


class _FakeDb:
    def __init__(self) -> None:
        self.statements = []
        self.calls = 0

    def execute(self, statement):  # noqa: ANN001
        self.statements.append(statement)
        self.calls += 1
        if self.calls % 2 == 1:
            return _CountResult(0)
        return _RowsResult([])


def test_article_query_service_applies_per_user_score_scope_when_provided() -> None:
    fake_db = _FakeDb()
    service = ArticleQueryService(fake_db)

    service.list_articles(score_user_id=uuid4())

    rendered_sql = " ".join(str(statement) for statement in fake_db.statements)
    assert "threat_scores.user_id" in rendered_sql


def test_article_query_service_does_not_force_user_filter_when_not_provided() -> None:
    fake_db = _FakeDb()
    service = ArticleQueryService(fake_db)

    service.list_articles(score_user_id=None)

    rendered_sql = " ".join(str(statement) for statement in fake_db.statements)
    assert "threat_scores.user_id" not in rendered_sql
