"""Helpers for server-sent events (SSE)."""

from __future__ import annotations

import json
import re
from typing import AsyncIterator

from fastapi.responses import StreamingResponse

from app.slices.chatbot.constants import (
    SSE_EVENT_DONE,
    SSE_EVENT_ERROR,
    SSE_EVENT_METADATA,
    SSE_EVENT_REFUSAL,
    SSE_EVENT_SOURCES,
    SSE_EVENT_START,
    SSE_EVENT_STATUS,
    SSE_EVENT_TOKEN,
)


SSE_HEARTBEAT = ": heartbeat\n\n"


def encode_sse_event(*, event: str, data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=True)
    return f"event: {event}\ndata: {payload}\n\n"


def sse_start_event(*, run_id: str) -> str:
    return encode_sse_event(event=SSE_EVENT_START, data={"run_id": run_id})


def sse_status_event(*, stage: str, detail: str | None = None) -> str:
    d: dict = {"stage": stage}
    if detail:
        d["detail"] = detail
    return encode_sse_event(event=SSE_EVENT_STATUS, data=d)


def sse_token_event(token: str) -> str:
    return encode_sse_event(event=SSE_EVENT_TOKEN, data={"token": token})


def sse_sources_event(sources: list[dict]) -> str:
    return encode_sse_event(event=SSE_EVENT_SOURCES, data={"sources": sources})


def sse_done_event(*, tokens_used: int, processing_time_ms: int) -> str:
    return encode_sse_event(
        event=SSE_EVENT_DONE,
        data={"tokens_used": tokens_used, "processing_time_ms": processing_time_ms},
    )


def sse_error_event(*, code: str, detail: str) -> str:
    return encode_sse_event(
        event=SSE_EVENT_ERROR,
        data={"error_code": code, "detail": detail},
    )


def sse_refusal_event(*, refusal_code: str, detail: str) -> str:
    return encode_sse_event(
        event=SSE_EVENT_REFUSAL,
        data={"refusal_code": refusal_code, "detail": detail},
    )


def sse_metadata_event(*, reasoning_mode: str, **extra: object) -> str:
    data: dict = {"reasoning_mode": reasoning_mode, **extra}
    return encode_sse_event(event=SSE_EVENT_METADATA, data=data)


async def iter_text_tokens(text: str) -> AsyncIterator[str]:
    for token in re.findall(r"\S+\s*", text):
        yield token


def sse_streaming_response(stream: AsyncIterator[str]) -> StreamingResponse:
    return StreamingResponse(
        stream,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
