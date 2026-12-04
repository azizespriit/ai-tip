"""Centralized HuggingFace model registry — pipelines disabled, will be re-implemented."""

from __future__ import annotations

import threading
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class HFModelRegistry:
    """Placeholder registry — NER and zero-shot pipelines are not yet implemented.

    Configuration settings (model IDs, device, dtype, cache dir) are preserved
    in config.py / .env for future use.
    """

    _instance: HFModelRegistry | None = None
    _instance_lock = threading.Lock()

    def __init__(self) -> None:
        pass

    @classmethod
    def get(cls) -> HFModelRegistry:
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def get_ner_pipeline(self) -> Any | None:
        return None

    def get_zeroshot_pipeline(self) -> Any | None:
        return None

    def warmup(self) -> dict[str, str]:
        status: dict[str, str] = {"ner": "disabled", "zeroshot": "disabled"}
        logger.info("hf_warmup_skipped_not_implemented", **status)
        return status

    def health_status(self) -> dict[str, Any]:
        return {
            "ner": {"status": "not_implemented"},
            "zeroshot": {"status": "not_implemented"},
        }


def get_hf_registry() -> HFModelRegistry:
    """Module-level convenience accessor for the singleton registry."""
    return HFModelRegistry.get()
