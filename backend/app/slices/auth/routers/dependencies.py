"""Auth dependencies and RBAC guards."""

from __future__ import annotations

from typing import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.common.exceptions import AuthenticationError, AuthorizationError
from app.core.db.session import SessionLocal
from app.core.infrastructure.cache.redis_client import redis_client
from app.slices.auth.repository import AuthRepository
from app.slices.auth.services.rate_limit import AuthRateLimiter
from app.slices.auth.services.service import AuthService

bearer_scheme = HTTPBearer(auto_error=False)


def get_db_session() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_auth_repository(db: Session = Depends(get_db_session)) -> AuthRepository:
    return AuthRepository(db)


def get_rate_limiter() -> AuthRateLimiter:
    return AuthRateLimiter(redis_client)


def get_auth_service(
    repository: AuthRepository = Depends(get_auth_repository),
    rate_limiter: AuthRateLimiter = Depends(get_rate_limiter),
) -> AuthService:
    return AuthService(repository=repository, rate_limiter=rate_limiter)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    service: AuthService = Depends(get_auth_service),
):
    if credentials is None:
        raise AuthenticationError(detail="Missing bearer token", error_code="AUTH_MISSING")
    return await service.get_current_user(credentials.credentials)


def require_roles(*allowed_roles: str) -> Callable:
    async def role_dependency(current_user=Depends(get_current_user)):
        if current_user.role not in allowed_roles:
            raise AuthorizationError(detail="Insufficient permissions", error_code="FORBIDDEN")
        return current_user

    return role_dependency
