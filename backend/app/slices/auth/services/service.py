"""Service layer for auth slice."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

import structlog

from app.core.common.exceptions import AuthenticationError, AuthorizationError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    generate_csrf_token,
    hash_password,
    verify_password,
)
from app.slices.auth.repository import AuthRepository
from app.slices.auth.schema.schemas import LoginRequest, RegisterRequest, UserAdminPatchRequest
from app.slices.auth.services.security_errors import (
    CsrfValidationError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    RefreshTokenReuseDetectedError,
    UserInactiveError,
    UserNotFoundError,
)
from app.slices.auth.services.token_helpers import hash_refresh_token

logger = structlog.get_logger(__name__)


@dataclass
class LoginResult:
    access_token: str
    refresh_token: str
    csrf_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime
    user: object


@dataclass
class RefreshResult:
    access_token: str
    refresh_token: str
    csrf_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime


class AuthService:
    def __init__(self, repository: AuthRepository, rate_limiter) -> None:
        self.repository = repository
        self.rate_limiter = rate_limiter

    async def register(self, payload: RegisterRequest):
        existing = self.repository.get_user_by_email(payload.email)
        if existing is not None:
            raise EmailAlreadyExistsError()

        hashed = hash_password(payload.password)
        user = self.repository.create_user(
            email=payload.email,
            hashed_password=hashed,
            full_name=payload.full_name,
            role=payload.role,
        )
        logger.info("user_registered", user_id=str(user.id), email=user.email)
        return user

    async def login(self, payload: LoginRequest, client_ip: str) -> LoginResult:
        self.rate_limiter.consume_login_attempt(client_ip)
        user = self.repository.get_user_by_email(payload.email)

        if user is None:
            raise InvalidCredentialsError()

        self.rate_limiter.check_lockout(user.id)

        if not verify_password(payload.password, user.hashed_password):
            self.rate_limiter.record_failed_login(user.id)
            raise InvalidCredentialsError()

        if not user.is_active:
            raise UserInactiveError()

        self.rate_limiter.clear_failed_login(user.id)
        self.repository.stamp_last_login(user)

        access_token, access_exp = create_access_token(str(user.id), user.email, user.role)
        refresh_token, refresh_exp = create_refresh_token(str(user.id), user.email, user.role)
        self.repository.create_refresh_token(
            user_id=user.id,
            token_hash=hash_refresh_token(refresh_token),
            expires_at=refresh_exp,
        )
        csrf_token = generate_csrf_token()
        logger.info("user_logged_in", user_id=str(user.id), email=user.email)

        return LoginResult(
            access_token=access_token,
            refresh_token=refresh_token,
            csrf_token=csrf_token,
            access_expires_at=access_exp,
            refresh_expires_at=refresh_exp,
            user=user,
        )

    async def refresh(self, *, refresh_token: str, csrf_cookie: str | None, csrf_header: str | None) -> RefreshResult:
        if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
            raise CsrfValidationError()

        payload = decode_jwt_token(refresh_token, expected_type="refresh")
        user_id = UUID(payload["sub"])
        token_hash = hash_refresh_token(refresh_token)

        existing = self.repository.get_refresh_token_by_hash(token_hash)
        if existing is None:
            raise AuthenticationError(detail="Invalid refresh token", error_code="INVALID_REFRESH_TOKEN")

        if existing.revoked:
            self.repository.revoke_all_refresh_tokens_for_user(user_id)
            raise RefreshTokenReuseDetectedError()

        if existing.expires_at < datetime.now(UTC):
            self.repository.revoke_refresh_token(existing)
            raise AuthenticationError(detail="Token expired", error_code="TOKEN_EXPIRED")

        user = self.repository.get_user_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        if not user.is_active:
            raise UserInactiveError()

        self.repository.revoke_refresh_token(existing)
        access_token, access_exp = create_access_token(str(user.id), user.email, user.role)
        new_refresh_token, refresh_exp = create_refresh_token(str(user.id), user.email, user.role)
        self.repository.create_refresh_token(
            user_id=user.id,
            token_hash=hash_refresh_token(new_refresh_token),
            expires_at=refresh_exp,
        )
        csrf_token = generate_csrf_token()

        return RefreshResult(
            access_token=access_token,
            refresh_token=new_refresh_token,
            csrf_token=csrf_token,
            access_expires_at=access_exp,
            refresh_expires_at=refresh_exp,
        )

    async def logout(self, *, user_id: UUID, refresh_token: str | None) -> None:
        if refresh_token:
            self.repository.revoke_refresh_token_by_hash(hash_refresh_token(refresh_token))
        self.repository.revoke_all_refresh_tokens_for_user(user_id)
        logger.info("user_logged_out", user_id=str(user_id))

    async def get_current_user(self, access_token: str):
        payload = decode_jwt_token(access_token, expected_type="access")
        user = self.repository.get_user_by_id(UUID(payload["sub"]))
        if user is None:
            raise UserNotFoundError()
        if not user.is_active:
            raise UserInactiveError()
        return user

    async def list_users(self):
        return self.repository.list_users()

    async def update_user(self, user_id: UUID, patch: UserAdminPatchRequest):
        user = self.repository.get_user_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        if patch.role is None and patch.is_active is None:
            raise AuthorizationError(detail="No fields to update", error_code="NO_UPDATES")
        return self.repository.update_user(user, role=patch.role, is_active=patch.is_active)

    async def delete_user(self, *, user_id: UUID, actor_user_id: UUID) -> None:
        if user_id == actor_user_id:
            raise AuthorizationError(
                detail="You cannot delete your own account",
                error_code="SELF_DELETE_FORBIDDEN",
            )
        user = self.repository.get_user_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        self.repository.delete_user(user)
        logger.info("admin_deleted_user", actor_user_id=str(actor_user_id), user_id=str(user_id))

    async def bulk_delete_users(
        self,
        *,
        user_ids: list[UUID],
        actor_user_id: UUID,
    ) -> tuple[int, int, int]:
        deduped_user_ids = list(dict.fromkeys(user_ids))
        requested = len(deduped_user_ids)
        if requested == 0:
            raise AuthorizationError(detail="No users provided", error_code="NO_USERS_PROVIDED")

        user_ids_to_delete = [user_id for user_id in deduped_user_ids if user_id != actor_user_id]
        found_users = self.repository.list_users_by_ids(user_ids_to_delete)
        processed = self.repository.delete_users(found_users)
        skipped = requested - processed
        logger.info(
            "admin_bulk_deleted_users",
            actor_user_id=str(actor_user_id),
            requested=requested,
            processed=processed,
            skipped=skipped,
        )
        return requested, processed, skipped
