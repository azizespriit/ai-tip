from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock
from uuid import uuid4

from app.slices.auth.repository import AuthRepository


def test_create_user_commits_and_refreshes():
    db = MagicMock()
    repository = AuthRepository(db)

    repository.create_user(email="a@b.com", hashed_password="hashed", full_name="A B")

    assert db.add.called
    assert db.commit.called
    assert db.refresh.called


def test_create_refresh_token_commits_and_refreshes():
    db = MagicMock()
    repository = AuthRepository(db)

    repository.create_refresh_token(
        user_id=uuid4(),
        token_hash="hash",
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )

    assert db.add.called
    assert db.commit.called
    assert db.refresh.called


def test_revoke_all_refresh_tokens_for_user_commits():
    token_a = type("RefreshObj", (), {"revoked": False})()
    token_b = type("RefreshObj", (), {"revoked": False})()

    db = MagicMock()
    execute_result = MagicMock()
    scalars_result = MagicMock()
    scalars_result.all.return_value = [token_a, token_b]
    execute_result.scalars.return_value = scalars_result
    db.execute.return_value = execute_result

    repository = AuthRepository(db)
    repository.revoke_all_refresh_tokens_for_user(uuid4())

    assert token_a.revoked is True
    assert token_b.revoked is True
    assert db.commit.called
