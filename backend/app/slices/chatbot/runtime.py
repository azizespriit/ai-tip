"""Startup/shutdown runtime hooks for chatbot dependencies."""

from __future__ import annotations

import structlog

from app.slices.chatbot.infrastructure import close_ollama_client

logger = structlog.get_logger(__name__)


async def warmup_chatbot_runtime() -> None:
    """Models lazy-load on first chatbot request. Startup warmup disabled."""
    logger.info("chatbot_warmup_skipped_lazy_load_mode")


async def shutdown_chatbot_runtime() -> None:
    await close_ollama_client()
