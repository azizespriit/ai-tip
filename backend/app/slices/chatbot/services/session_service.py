"""Session and history service for chatbot persistence workflows."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from app.core.common.exceptions import NotFoundError
from app.core.common.pagination import PageMeta
from app.slices.chatbot.repository import ChatbotRepository
from app.slices.chatbot.schemas.mappers import map_message_to_response
from app.slices.chatbot.schemas.responses import (
    ChatMessageListResponse,
    ChatSessionListResponse,
    ChatSessionResponse,
    DeleteSessionResponse,
)


class ChatSessionService:
    def __init__(self, repository: ChatbotRepository) -> None:
        self.repository = repository

    async def create_session(
        self, *, user_id: UUID, title: str | None, document_id: UUID | None = None,
    ) -> ChatSessionResponse:
        normalized_title = self._normalize_title(title)
        session = await self.repository.create_session(
            user_id=user_id,
            title=normalized_title,
            document_id=document_id,
        )
        await self.repository.db.commit()
        return self._to_session_response(session)

    async def list_sessions(
        self, *, user_id: UUID, page: int, per_page: int
    ) -> ChatSessionListResponse:
        offset = (page - 1) * per_page
        sessions, total = await self.repository.list_sessions(
            user_id=user_id, offset=offset, limit=per_page
        )
        pages = (total + per_page - 1) // per_page if total > 0 else 0
        return ChatSessionListResponse(
            items=[self._to_session_response(item) for item in sessions],
            meta=PageMeta(total=total, page=page, per_page=per_page, pages=pages),
        )

    async def delete_session(
        self, *, user_id: UUID, session_id: UUID
    ) -> DeleteSessionResponse:
        session = await self.repository.get_session_for_user(
            session_id=session_id, user_id=user_id
        )
        if session is None:
            raise NotFoundError(
                detail="Chat session not found", error_code="CHAT_SESSION_NOT_FOUND"
            )

        await self.repository.delete_session(session)
        await self.repository.db.commit()
        return DeleteSessionResponse(message="Chat session deleted")

    async def list_messages(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
        page: int,
        per_page: int,
    ) -> ChatMessageListResponse:
        session = await self.repository.get_session_for_user(
            session_id=session_id, user_id=user_id
        )
        if session is None:
            raise NotFoundError(
                detail="Chat session not found", error_code="CHAT_SESSION_NOT_FOUND"
            )

        offset = (page - 1) * per_page
        messages, total = await self.repository.list_messages(
            session_id=session.id, offset=offset, limit=per_page
        )
        pages = (total + per_page - 1) // per_page if total > 0 else 0

        return ChatMessageListResponse(
            items=[map_message_to_response(message) for message in messages],
            meta=PageMeta(total=total, page=page, per_page=per_page, pages=pages),
        )

    @staticmethod
    def _normalize_title(title: str | None) -> str | None:
        if title is None:
            return None
        normalized = " ".join(title.split()).strip()
        if not normalized:
            return f"Session {datetime.now(UTC).strftime('%Y-%m-%d %H:%M')}"
        return normalized[:255]

    @staticmethod
    def _to_session_response(session) -> ChatSessionResponse:
        return ChatSessionResponse(
            session_id=session.id,
            title=session.title,
            message_count=session.message_count,
            document_id=getattr(session, "document_id", None),
            created_at=session.created_at,
            updated_at=session.updated_at,
        )
