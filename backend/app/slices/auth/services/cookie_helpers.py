"""Cookie helpers for refresh and CSRF tokens."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import Response

from app.core.config import settings


def set_auth_cookies(response: Response, *, refresh_token: str, csrf_token: str, refresh_expires_at: datetime) -> None:
    max_age = int((refresh_expires_at - datetime.now(UTC)).total_seconds())
    max_age = max(max_age, 0)

    response.set_cookie(
        key=settings.auth_refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=max_age,
        path=settings.cookie_path,
        domain=settings.cookie_domain,
    )
    response.set_cookie(
        key=settings.auth_csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=max_age,
        path=settings.cookie_path,
        domain=settings.cookie_domain,
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(
        key=settings.auth_refresh_cookie_name,
        path=settings.cookie_path,
        domain=settings.cookie_domain,
    )
    response.delete_cookie(
        key=settings.auth_csrf_cookie_name,
        path=settings.cookie_path,
        domain=settings.cookie_domain,
    )
