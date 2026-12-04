"""Auth-specific exception types."""

from app.core.common.exceptions import (
    AccountLockedError,
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    RateLimitedError,
)


class InvalidCredentialsError(AuthenticationError):
    def __init__(self) -> None:
        super().__init__(detail="Invalid email or password", error_code="INVALID_CREDENTIALS")


class EmailAlreadyExistsError(ConflictError):
    def __init__(self) -> None:
        super().__init__(detail="Email already registered", error_code="EMAIL_EXISTS")


class RefreshTokenMissingError(AuthenticationError):
    def __init__(self) -> None:
        super().__init__(detail="Refresh token is missing", error_code="REFRESH_TOKEN_MISSING")


class RefreshTokenReuseDetectedError(AuthenticationError):
    def __init__(self) -> None:
        super().__init__(detail="Refresh token reuse detected", error_code="TOKEN_REUSE_DETECTED")


class CsrfValidationError(AuthorizationError):
    def __init__(self) -> None:
        super().__init__(detail="Invalid CSRF token", error_code="CSRF_INVALID")


class UserInactiveError(AuthorizationError):
    def __init__(self) -> None:
        super().__init__(detail="User account is inactive", error_code="USER_INACTIVE")


class UserNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__(detail="User not found", error_code="USER_NOT_FOUND")


__all__ = [
    "AccountLockedError",
    "CsrfValidationError",
    "EmailAlreadyExistsError",
    "InvalidCredentialsError",
    "RateLimitedError",
    "RefreshTokenMissingError",
    "RefreshTokenReuseDetectedError",
    "UserInactiveError",
    "UserNotFoundError",
]
