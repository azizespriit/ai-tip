"""Global exception middleware with structured error responses."""

from __future__ import annotations

from datetime import UTC, datetime
from http import HTTPStatus
import uuid

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.middleware.base import BaseHTTPMiddleware
import structlog

from app.core.common.exceptions import AppException

logger = structlog.get_logger(__name__)


class ExceptionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        structlog.contextvars.bind_contextvars(request_id=request_id, path=str(request.url.path))

        try:
            response = await call_next(request)
        except AppException as exc:
            response = _structured_error_response(
                status_code=exc.status_code,
                detail=exc.detail,
                error_code=exc.error_code,
                request_id=request_id,
                extra=exc.extra,
            )
        except RequestValidationError as exc:
            response = _structured_error_response(
                status_code=HTTPStatus.BAD_REQUEST,
                detail="Validation error",
                error_code="VALIDATION_ERROR",
                request_id=request_id,
                extra={"errors": exc.errors()},
            )
        except ValidationError as exc:
            response = _structured_error_response(
                status_code=HTTPStatus.BAD_REQUEST,
                detail="Validation error",
                error_code="VALIDATION_ERROR",
                request_id=request_id,
                extra={"errors": exc.errors()},
            )
        except HTTPException as exc:
            response = _structured_error_response(
                status_code=exc.status_code,
                detail=str(exc.detail),
                error_code=_http_error_code(exc.status_code),
                request_id=request_id,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("unhandled_exception", request_id=request_id, error=str(exc))
            response = _structured_error_response(
                status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
                detail="Internal server error",
                error_code="INTERNAL_SERVER_ERROR",
                request_id=request_id,
            )
        finally:
            structlog.contextvars.clear_contextvars()

        response.headers["X-Request-ID"] = request_id
        return response


def _structured_error_response(
    *,
    status_code: int,
    detail: str,
    error_code: str,
    request_id: str,
    extra: dict | None = None,
) -> JSONResponse:
    payload = {
        "detail": detail,
        "error_code": error_code,
        "request_id": request_id,
        "timestamp": datetime.now(UTC).isoformat(),
    }
    if extra:
        payload["meta"] = extra
    return JSONResponse(status_code=status_code, content=payload)


def _http_error_code(status_code: int) -> str:
    if status_code == HTTPStatus.BAD_REQUEST:
        return "BAD_REQUEST"
    if status_code == HTTPStatus.UNAUTHORIZED:
        return "UNAUTHORIZED"
    if status_code == HTTPStatus.FORBIDDEN:
        return "FORBIDDEN"
    if status_code == HTTPStatus.NOT_FOUND:
        return "NOT_FOUND"
    if status_code == HTTPStatus.CONFLICT:
        return "CONFLICT"
    if status_code == HTTPStatus.TOO_MANY_REQUESTS:
        return "RATE_LIMITED"
    return "HTTP_ERROR"
