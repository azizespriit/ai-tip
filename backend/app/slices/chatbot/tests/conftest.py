"""Shared fixtures for chatbot slice tests."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest

from app.core.common.pagination import PageMeta
from app.main import app
from app.slices.auth.routers.dependencies import get_current_user
from app.slices.chatbot.dependencies import get_chatbot_service
from app.slices.chatbot.schemas import (
    ChatMessageListResponse,
    ChatMessageResponse,
    ChatSessionListResponse,
    ChatSessionResponse,
    CreateSessionRequest,
    DeleteSessionResponse,
    SendMessageRequest,
)
from app.slices.chatbot.streaming import (
    sse_done_event,
    sse_sources_event,
    sse_token_event,
)


class FakeRouterChatbotService:
    def __init__(self, user_id: UUID) -> None:
        self.user_id = user_id
        self.sessions: dict[UUID, dict] = {}
        self.messages: dict[UUID, list[dict]] = {}

    async def create_session(
        self, *, user_id: UUID, payload: CreateSessionRequest
    ) -> ChatSessionResponse:
        now = datetime.now(UTC)
        session_id = uuid4()
        title = payload.title or "New chat session"
        self.sessions[session_id] = {
            "id": session_id,
            "user_id": user_id,
            "title": title,
            "message_count": 0,
            "created_at": now,
            "updated_at": now,
        }
        self.messages[session_id] = []
        return ChatSessionResponse(
            session_id=session_id,
            title=title,
            message_count=0,
            created_at=now,
            updated_at=now,
        )

    async def list_sessions(
        self, *, user_id: UUID, page: int, per_page: int
    ) -> ChatSessionListResponse:
        items = [
            ChatSessionResponse(
                session_id=session["id"],
                title=session["title"],
                message_count=session["message_count"],
                created_at=session["created_at"],
                updated_at=session["updated_at"],
            )
            for session in self.sessions.values()
            if session["user_id"] == user_id
        ]
        return ChatSessionListResponse(
            items=items,
            meta=PageMeta(
                total=len(items), page=page, per_page=per_page, pages=1 if items else 0
            ),
        )

    async def delete_session(
        self, *, user_id: UUID, session_id: UUID
    ) -> DeleteSessionResponse:
        self.sessions.pop(session_id, None)
        self.messages.pop(session_id, None)
        return DeleteSessionResponse(message="Chat session deleted")

    async def list_messages(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
        page: int,
        per_page: int,
    ) -> ChatMessageListResponse:
        raw_messages = self.messages.get(session_id, [])
        items = [
            ChatMessageResponse(
                message_id=item["id"],
                role=item["role"],
                content=item["content"],
                sources=[],
                created_at=item["created_at"],
            )
            for item in raw_messages
        ]
        return ChatMessageListResponse(
            items=items,
            meta=PageMeta(
                total=len(items), page=page, per_page=per_page, pages=1 if items else 0
            ),
        )

    async def stream_session_message(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
        payload: SendMessageRequest,
    ):
        now = datetime.now(UTC)
        self.messages.setdefault(session_id, []).append(
            {
                "id": uuid4(),
                "role": "user",
                "content": payload.content,
                "created_at": now,
            }
        )

        async def stream():
            yield sse_token_event("Architecture ")
            yield sse_token_event("answer")
            yield sse_sources_event(
                [
                    {
                        "chunk_index": 1,
                        "section": "Network Architecture",
                        "page": 2,
                        "retrieval_score": 0.88,
                        "rerank_score": 0.74,
                    }
                ]
            )
            yield sse_done_event(tokens_used=2, processing_time_ms=35)

        return stream()


@pytest.fixture
def router_user_id() -> UUID:
    return uuid4()


@pytest.fixture
def fake_chatbot_service(router_user_id: UUID) -> FakeRouterChatbotService:
    return FakeRouterChatbotService(user_id=router_user_id)


@pytest.fixture
def client(fake_chatbot_service: FakeRouterChatbotService, router_user_id: UUID):
    async def _current_user_override():
        return SimpleNamespace(id=router_user_id, role="analyst")

    app.dependency_overrides[get_chatbot_service] = lambda: fake_chatbot_service
    app.dependency_overrides[get_current_user] = _current_user_override

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
