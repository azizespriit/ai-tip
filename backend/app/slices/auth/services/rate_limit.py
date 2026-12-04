"""Redis-backed rate limiting and lockout helpers for auth."""

from __future__ import annotations

import uuid

from redis import Redis
from redis.exceptions import RedisError

from app.core.common.exceptions import (
    AccountLockedError,
    DependencyUnavailableError,
    RateLimitedError,
)
from app.core.config import settings


class AuthRateLimiter:
    def __init__(self, redis_client: Redis) -> None:
        self._redis = redis_client

    def consume_login_attempt(self, client_ip: str) -> None:
        key = self._rate_limit_key(client_ip)
        try:
            attempts = self._redis.incr(key)
            if attempts == 1:
                self._redis.expire(key, settings.login_rate_limit_window_seconds)
            if attempts > settings.login_rate_limit_attempts:
                raise RateLimitedError()
        except RedisError as exc:
            raise DependencyUnavailableError(detail="Redis unavailable for login rate limiting") from exc

    def check_lockout(self, user_id: uuid.UUID) -> None:
        try:
            if self._redis.exists(self._lockout_key(user_id)):
                raise AccountLockedError()
        except RedisError as exc:
            raise DependencyUnavailableError(detail="Redis unavailable for account lockout checks") from exc

    def record_failed_login(self, user_id: uuid.UUID) -> None:
        fail_key = self._failed_login_key(user_id)
        try:
            attempts = self._redis.incr(fail_key)
            if attempts == 1:
                self._redis.expire(fail_key, settings.account_lockout_seconds)
            if attempts >= settings.account_lockout_attempts:
                self._redis.set(self._lockout_key(user_id), "1", ex=settings.account_lockout_seconds)
                self._redis.delete(fail_key)
                raise AccountLockedError()
        except RedisError as exc:
            raise DependencyUnavailableError(detail="Redis unavailable for failed-login tracking") from exc

    def clear_failed_login(self, user_id: uuid.UUID) -> None:
        try:
            self._redis.delete(self._failed_login_key(user_id))
            self._redis.delete(self._lockout_key(user_id))
        except RedisError as exc:
            raise DependencyUnavailableError(detail="Redis unavailable for lockout reset") from exc

    def _rate_limit_key(self, client_ip: str) -> str:
        return f"ratelimit:login:{client_ip}"

    def _failed_login_key(self, user_id: uuid.UUID) -> str:
        return f"failed_login:{user_id}"

    def _lockout_key(self, user_id: uuid.UUID) -> str:
        return f"lockout:{user_id}"
