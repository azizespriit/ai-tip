"""Chatbot schema contracts."""

from app.slices.chatbot.schemas.requests import CreateSessionRequest, SendMessageRequest
from app.slices.chatbot.schemas.responses import (
    ChatMessageListResponse,
    ChatMessageResponse,
    ChatSessionListResponse,
    ChatSessionResponse,
    DeleteSessionResponse,
    SourceReference,
)

__all__ = [
    "CreateSessionRequest",
    "SendMessageRequest",
    "ChatSessionResponse",
    "ChatSessionListResponse",
    "ChatMessageResponse",
    "ChatMessageListResponse",
    "DeleteSessionResponse",
    "SourceReference",
]
