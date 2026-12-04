from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.slices.auth.routers.dependencies import get_auth_service, get_current_user
from app.slices.auth.services.service import LoginResult, RefreshResult


class FakeAuthService:
    def __init__(self) -> None:
        now = datetime.now(UTC)
        self.now = now
        self.user = SimpleNamespace(
            id=uuid4(),
            email="admin@example.com",
            full_name="Admin User",
            role="admin",
            is_active=True,
            created_at=now,
            updated_at=now,
        )

    async def register(self, payload):
        return SimpleNamespace(
            id=uuid4(),
            email=payload.email,
            full_name=payload.full_name,
            role=payload.role,
            is_active=True,
            created_at=self.now,
            updated_at=self.now,
        )

    async def login(self, payload, client_ip: str):
        return LoginResult(
            access_token="access-token",
            refresh_token="refresh-token",
            csrf_token="csrf-token",
            access_expires_at=self.now + timedelta(minutes=15),
            refresh_expires_at=self.now + timedelta(days=7),
            user=self.user,
        )

    async def refresh(self, *, refresh_token: str, csrf_cookie: str | None, csrf_header: str | None):
        return RefreshResult(
            access_token="new-access",
            refresh_token="new-refresh",
            csrf_token="new-csrf",
            access_expires_at=self.now + timedelta(minutes=15),
            refresh_expires_at=self.now + timedelta(days=7),
        )

    async def logout(self, *, user_id, refresh_token: str | None):
        return None

    async def get_current_user(self, access_token: str):
        return self.user

    async def list_users(self):
        return [self.user] if self.user is not None else []

    async def update_user(self, user_id, patch):
        if patch.role is not None:
            self.user.role = patch.role
        if patch.is_active is not None:
            self.user.is_active = patch.is_active
        return self.user

    async def delete_user(self, *, user_id, actor_user_id):
        if self.user.id == user_id:
            self.user = None
        return None

    async def bulk_delete_users(self, *, user_ids, actor_user_id):
        requested = len(user_ids)
        skipped = 1 if actor_user_id in user_ids else 0
        processed = requested - skipped
        if self.user and self.user.id in user_ids and self.user.id != actor_user_id:
            self.user = None
        return requested, processed, skipped


@pytest.fixture
def fake_auth_service() -> FakeAuthService:
    return FakeAuthService()


@pytest.fixture
def client(fake_auth_service: FakeAuthService):
    async def _current_user_override():
        return fake_auth_service.user

    app.dependency_overrides[get_auth_service] = lambda: fake_auth_service
    app.dependency_overrides[get_current_user] = _current_user_override

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
