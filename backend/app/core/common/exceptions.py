"""Shared exception contracts."""

from __future__ import annotations


class AppException(Exception):
    """Base application exception for all slices."""

    def __init__(
        self,
        *,
        detail: str,
        error_code: str,
        status_code: int,
        extra: dict | None = None,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        self.error_code = error_code
        self.status_code = status_code
        self.extra = extra


class ValidationAppError(AppException):
    def __init__(self, detail: str = "Validation error", error_code: str = "VALIDATION_ERROR") -> None:
        super().__init__(detail=detail, error_code=error_code, status_code=400)


class AuthenticationError(AppException):
    def __init__(self, detail: str = "Unauthorized", error_code: str = "UNAUTHORIZED") -> None:
        super().__init__(detail=detail, error_code=error_code, status_code=401)


class AuthorizationError(AppException):
    def __init__(self, detail: str = "Forbidden", error_code: str = "FORBIDDEN") -> None:
        super().__init__(detail=detail, error_code=error_code, status_code=403)


class NotFoundError(AppException):
    def __init__(self, detail: str = "Not found", error_code: str = "NOT_FOUND") -> None:
        super().__init__(detail=detail, error_code=error_code, status_code=404)


class ConflictError(AppException):
    def __init__(self, detail: str = "Conflict", error_code: str = "CONFLICT") -> None:
        super().__init__(detail=detail, error_code=error_code, status_code=409)


class AccountLockedError(AppException):
    def __init__(self, detail: str = "Account locked. Try again later.", error_code: str = "ACCOUNT_LOCKED") -> None:
        super().__init__(detail=detail, error_code=error_code, status_code=423)


class RateLimitedError(AppException):
    def __init__(self, detail: str = "Too many login attempts", error_code: str = "RATE_LIMITED") -> None:
        super().__init__(detail=detail, error_code=error_code, status_code=429)


class DependencyUnavailableError(AppException):
    """Raised when an infrastructure dependency is unavailable."""

    def __init__(self, detail: str = "Dependency unavailable") -> None:
        super().__init__(detail=detail, error_code="DEPENDENCY_UNAVAILABLE", status_code=503)
