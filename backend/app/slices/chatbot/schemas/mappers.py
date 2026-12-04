"""Schema mapper utilities for chatbot responses."""

from __future__ import annotations

from pydantic import ValidationError

from app.slices.chatbot.models import ChatMessage
from app.slices.chatbot.schemas.responses import ChatMessageResponse, SourceReference


def map_message_to_response(message: ChatMessage) -> ChatMessageResponse:
    sources_payload = []
    raw_sources = (
        (message.sources_json or {}).get("sources", []) if message.sources_json else []
    )
    if isinstance(raw_sources, list):
        for item in raw_sources:
            if isinstance(item, dict):
                try:
                    sources_payload.append(SourceReference.model_validate(item))
                except ValidationError:
                    continue

    # Extract refusal_code and reasoning_mode from stored metadata.
    metadata = message.sources_json if isinstance(message.sources_json, dict) else {}
    refusal_code = metadata.get("refusal_code") if isinstance(metadata.get("refusal_code"), str) else None
    reasoning_mode = metadata.get("reasoning_mode") if isinstance(metadata.get("reasoning_mode"), str) else None

    return ChatMessageResponse(
        message_id=message.id,
        role=message.role,
        status=message.status,
        content=message.content,
        sources=sources_payload,
        run_id=message.run_id,
        failure_code=message.failure_code,
        refusal_code=refusal_code,
        reasoning_mode=reasoning_mode,
        latency_ms=message.latency_ms,
        created_at=message.created_at,
    )
