from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.core.common.exceptions import AuthorizationError
from app.slices.auth.schema.schemas import LoginRequest, RegisterRequest, UserAdminPatchRequest
from app.slices.auth.services.security_errors import EmailAlreadyExistsError, InvalidCredentialsError, RefreshTokenReuseDetectedError
from app.slices.auth.services.service import AuthService


class RepoStub:
    def __init__(self):
        self.user = None
        self.revoked_all = False
        self.deleted_user_ids = []

    def get_user_by_email(self, email: str):
        return self.user

    def create_user(self, *, email: str, hashed_password: str, full_name: str, role: str = "viewer"):
        now = datetime.now(UTC)
        self.user = type(
            "UserObj",
            (),
            {
                "id": uuid4(),
                "email": email,
                "full_name": full_name,
                "role": role,
                "is_active": True,
                "created_at": now,
                "updated_at": now,
                "hashed_password": hashed_password,
            },
        )()
        return self.user

    def get_user_by_id(self, user_id):
        return self.user

    def create_refresh_token(self, *, user_id, token_hash: str, expires_at):
        return type("RefreshObj", (), {"user_id": user_id, "token_hash": token_hash, "expires_at": expires_at, "revoked": False})()

    def get_refresh_token_by_hash(self, token_hash: str):
        return self.refresh_obj

    def revoke_refresh_token(self, refresh_token):
        refresh_token.revoked = True

    def revoke_all_refresh_tokens_for_user(self, user_id):
        self.revoked_all = True

    def revoke_refresh_token_by_hash(self, token_hash: str):
        return None

    def list_users(self):
        return [self.user] if self.user else []

    def update_user(self, user, *, role, is_active):
        if role is not None:
            user.role = role
        if is_active is not None:
            user.is_active = is_active
        return user

    def list_users_by_ids(self, user_ids):
        if self.user and self.user.id in user_ids:
            return [self.user]
        return []

    def delete_user(self, user):
        self.deleted_user_ids.append(user.id)
        if self.user and self.user.id == user.id:
            self.user = None

    def delete_users(self, users):
        for user in users:
            self.deleted_user_ids.append(user.id)
            if self.user and self.user.id == user.id:
                self.user = None
        return len(users)


class LimiterStub:
    def consume_login_attempt(self, client_ip: str):
        return None

    def check_lockout(self, user_id):
        return None

    def record_failed_login(self, user_id):
        return None

    def clear_failed_login(self, user_id):
        return None


@pytest.mark.asyncio
async def test_register_duplicate_email_raises():
    repo = RepoStub()
    repo.user = object()
    service = AuthService(repo, LimiterStub())

    with pytest.raises(EmailAlreadyExistsError):
        await service.register(RegisterRequest(email="a@b.com", password="Password123", full_name="A B"))


@pytest.mark.asyncio
async def test_register_allows_analyst_role():
    repo = RepoStub()
    service = AuthService(repo, LimiterStub())

    user = await service.register(
        RegisterRequest(
            email="analyst@example.com",
            password="Password123",
            full_name="Analyst User",
            role="analyst",
        )
    )

    assert user.role == "analyst"


@pytest.mark.asyncio
async def test_login_invalid_password_raises(monkeypatch):
    repo = RepoStub()
    repo.user = type(
        "UserObj",
        (),
        {
            "id": uuid4(),
            "email": "x@example.com",
            "hashed_password": "hash",
            "is_active": True,
            "role": "viewer",
        },
    )()

    service = AuthService(repo, LimiterStub())
    monkeypatch.setattr("app.slices.auth.services.service.verify_password", lambda plain, hashed: False)

    with pytest.raises(InvalidCredentialsError):
        await service.login(LoginRequest(email="x@example.com", password="wrong"), client_ip="127.0.0.1")


@pytest.mark.asyncio
async def test_refresh_reuse_revokes_all(monkeypatch):
    repo = RepoStub()
    user_id = uuid4()
    repo.user = type(
        "UserObj",
        (),
        {
            "id": user_id,
            "email": "x@example.com",
            "hashed_password": "hash",
            "is_active": True,
            "role": "viewer",
        },
    )()
    repo.refresh_obj = type(
        "RefreshObj",
        (),
        {
            "user_id": user_id,
            "revoked": True,
            "expires_at": datetime.now(UTC) + timedelta(days=1),
        },
    )()

    service = AuthService(repo, LimiterStub())
    monkeypatch.setattr(
        "app.slices.auth.services.service.decode_jwt_token",
        lambda token, expected_type: {"sub": str(user_id), "token_type": "refresh"},
    )

    with pytest.raises(RefreshTokenReuseDetectedError):
        await service.refresh(refresh_token="token", csrf_cookie="a", csrf_header="a")

    assert repo.revoked_all is True


@pytest.mark.asyncio
async def test_update_user_requires_fields():
    repo = RepoStub()
    repo.create_user(email="x@example.com", hashed_password="hash", full_name="Name")
    service = AuthService(repo, LimiterStub())

    with pytest.raises(AuthorizationError):
        await service.update_user(repo.user.id, UserAdminPatchRequest())


@pytest.mark.asyncio
async def test_delete_user_success():
    repo = RepoStub()
    repo.create_user(email="x@example.com", hashed_password="hash", full_name="Name")
    service = AuthService(repo, LimiterStub())

    actor_id = uuid4()
    await service.delete_user(user_id=repo.user.id, actor_user_id=actor_id)
    assert len(repo.deleted_user_ids) == 1


@pytest.mark.asyncio
async def test_delete_user_rejects_self_delete():
    repo = RepoStub()
    repo.create_user(email="x@example.com", hashed_password="hash", full_name="Name")
    service = AuthService(repo, LimiterStub())

    with pytest.raises(AuthorizationError):
        await service.delete_user(user_id=repo.user.id, actor_user_id=repo.user.id)


@pytest.mark.asyncio
async def test_bulk_delete_users_counts_processed_and_skipped():
    repo = RepoStub()
    repo.create_user(email="x@example.com", hashed_password="hash", full_name="Name")
    service = AuthService(repo, LimiterStub())

    requested, processed, skipped = await service.bulk_delete_users(
        user_ids=[repo.user.id, uuid4()],
        actor_user_id=uuid4(),
    )
    assert requested == 2
    assert processed == 1
    assert skipped == 1
