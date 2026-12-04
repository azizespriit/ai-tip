"""Tests for SSE streaming helpers."""

from __future__ import annotations

import pytest

from app.slices.chatbot.streaming import (
    encode_sse_event,
    iter_text_tokens,
    sse_done_event,
    sse_sources_event,
    sse_token_event,
)


def test_encode_sse_event_format() -> None:
    event = encode_sse_event(event="token", data={"token": "DMZ"})
    assert event.startswith("event: token")
    assert 'data: {"token": "DMZ"}' in event
    assert event.endswith("\n\n")


def test_sse_done_event_contains_metadata() -> None:
    event = sse_done_event(tokens_used=42, processing_time_ms=1500)
    assert "event: done" in event
    assert '"tokens_used": 42' in event
    assert '"processing_time_ms": 1500' in event


@pytest.mark.asyncio
async def test_iter_text_tokens_preserves_word_boundaries() -> None:
    parts = []
    async for token in iter_text_tokens("Hello DMZ world"):
        parts.append(token)

    assert "".join(parts) == "Hello DMZ world"


def test_sse_token_and_sources_helpers() -> None:
    token_event = sse_token_event("DMZ ")
    sources_event = sse_sources_event([{"chunk_index": 1}])
    assert "event: token" in token_event
    assert "event: sources" in sources_event
