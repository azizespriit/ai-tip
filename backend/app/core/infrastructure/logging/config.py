"""Structlog + stdlib logging configuration.

Structlog renders the final JSON line.  Third-party loggers (uvicorn,
huggingface_hub, etc.) go through stdlib and are formatted by
``JsonFormatter`` so every line in stdout is valid JSON.
"""

from __future__ import annotations

import logging
import sys
import warnings

from pythonjsonlogger import jsonlogger
import structlog


class RequestIdFilter(logging.Filter):
    """Ensure every stdlib record carries a ``request_id`` attribute."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = "-"
        return True


def configure_logging(level: str = "INFO") -> None:
    # ── silence noisy third-party loggers ────────────────────────────
    logging.getLogger("huggingface_hub").setLevel(logging.ERROR)
    logging.getLogger("transformers").setLevel(logging.ERROR)
    logging.getLogger("passlib").setLevel(logging.ERROR)
    warnings.filterwarnings("ignore", message=".*torch_dtype.*is deprecated.*")

    # ── stdlib root handler (for non-structlog libraries) ────────────
    root_logger = logging.getLogger()
    root_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.addFilter(RequestIdFilter())
    formatter = jsonlogger.JsonFormatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s %(request_id)s",
    )
    handler.setFormatter(formatter)
    root_logger.addHandler(handler)
    root_logger.setLevel(level.upper())

    # ── structlog → stdlib bridge ────────────────────────────────────
    # Structlog emits through stdlib so the JSON formatter above
    # handles the final serialisation — no double-encoding.
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Replace the stdlib formatter with structlog's ProcessorFormatter
    # so structlog events are rendered as flat JSON (not nested).
    structlog_formatter = structlog.stdlib.ProcessorFormatter(
        processor=structlog.dev.ConsoleRenderer()
        if level.upper() == "DEBUG"
        else structlog.processors.JSONRenderer(),
        foreign_pre_chain=[
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.format_exc_info,
        ],
    )
    handler.setFormatter(structlog_formatter)
