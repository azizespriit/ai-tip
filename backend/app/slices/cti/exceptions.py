"""CTI-specific errors."""

from app.core.common.exceptions import ConflictError, NotFoundError, ValidationAppError


class SourceNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__(detail="CTI source not found", error_code="CTI_SOURCE_NOT_FOUND")


class SourceNameConflictError(ConflictError):
    def __init__(self) -> None:
        super().__init__(detail="CTI source name already exists", error_code="CTI_SOURCE_NAME_EXISTS")


class UnsupportedSourceTypeError(ValidationAppError):
    def __init__(self, source_type: str) -> None:
        super().__init__(
            detail=f"Unsupported CTI source type '{source_type}'",
            error_code="CTI_SOURCE_TYPE_UNSUPPORTED",
        )


class InvalidApiSubtypeError(ValidationAppError):
    def __init__(self, detail: str) -> None:
        super().__init__(
            detail=detail,
            error_code="CTI_API_SUBTYPE_INVALID",
        )
