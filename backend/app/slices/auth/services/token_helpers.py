"""Token extraction helpers for auth slice."""

from __future__ import annotations

from fastapi import Request

from app.core.security import hash_token


def get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def hash_refresh_token(token: str) -> str:
    return hash_token(token)
