"""Async persistence repository for chatbot sessions and messages."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Select, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.slices.architecture.models import ArchitectureChunk
from app.slices.chatbot.models import ChatMessage, ChatSession


class ChatbotRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_session(
        self, *, user_id: UUID, title: str | None, document_id: UUID | None = None,
    ) -> ChatSession:
        session = ChatSession(user_id=user_id, title=title, document_id=document_id)
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)
        return session

    async def list_sessions(
        self, *, user_id: UUID, offset: int, limit: int
    ) -> tuple[list[ChatSession], int]:
        base_stmt: Select = select(ChatSession).where(ChatSession.user_id == user_id)
        total_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int((await self.db.execute(total_stmt)).scalar_one())

        sessions_stmt = base_stmt.order_by(ChatSession.updated_at.desc()).offset(offset).limit(limit)
        sessions = list((await self.db.execute(sessions_stmt)).scalars().all())
        return sessions, total

    async def get_session_for_user(self, *, session_id: UUID, user_id: UUID) -> ChatSession | None:
        stmt = select(ChatSession).where(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id,
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def delete_session(self, session: ChatSession) -> None:
        await self.db.delete(session)

    async def create_user_message(
        self,
        *,
        session: ChatSession,
        content: str,
        idempotency_key: str | None,
    ) -> ChatMessage:
        normalized = content.strip()
        message = ChatMessage(
            session_id=session.id,
            role="user",
            status="completed",
            content=normalized,
            idempotency_key=idempotency_key,
            token_count=max(1, len(normalized.split())),
            updated_at=datetime.now(UTC),
        )
        self.db.add(message)
        await self.db.flush()
        await self._increment_message_count(session_id=session.id)
        await self.db.refresh(message)
        return message

    async def get_user_message_by_idempotency(
        self,
        *,
        session_id: UUID,
        idempotency_key: str,
    ) -> ChatMessage | None:
        stmt = select(ChatMessage).where(
            ChatMessage.session_id == session_id,
            ChatMessage.role == "user",
            ChatMessage.idempotency_key == idempotency_key,
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_assistant_message_for_user_message(
        self,
        *,
        session_id: UUID,
        user_message_id: UUID,
    ) -> ChatMessage | None:
        # Assistant messages are created after a user message, so use timestamp ordering window.
        user_stmt = select(ChatMessage.created_at).where(ChatMessage.id == user_message_id)
        user_created = (await self.db.execute(user_stmt)).scalar_one_or_none()
        if user_created is None:
            return None
        stmt = (
            select(ChatMessage)
            .where(
                ChatMessage.session_id == session_id,
                ChatMessage.role == "assistant",
                ChatMessage.created_at >= user_created,
            )
            .order_by(ChatMessage.created_at.asc())
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create_assistant_placeholder(
        self,
        *,
        session: ChatSession,
        run_id: UUID,
        model_name: str,
        metadata: dict | None = None,
    ) -> ChatMessage:
        message = ChatMessage(
            session_id=session.id,
            role="assistant",
            status="in_progress",
            content="",
            run_id=run_id,
            model_name=model_name,
            sources_json=metadata,
            updated_at=datetime.now(UTC),
        )
        self.db.add(message)
        await self.db.flush()
        await self._increment_message_count(session_id=session.id)
        await self.db.refresh(message)
        return message

    async def finalize_assistant_message(
        self,
        *,
        message: ChatMessage,
        status: str,
        content: str,
        sources_json: dict | None,
        retrieval_trace_json: dict | None,
        output_tokens: int,
        latency_ms: int,
        failure_code: str | None = None,
    ) -> ChatMessage:
        message.status = status
        message.content = content.strip()
        message.sources_json = sources_json
        message.retrieval_trace_json = retrieval_trace_json
        message.output_tokens = output_tokens
        message.token_count = output_tokens
        message.latency_ms = latency_ms
        message.failure_code = failure_code
        message.updated_at = datetime.now(UTC)
        self.db.add(message)
        await self.db.flush()
        await self.db.refresh(message)
        return message

    async def update_session_title(self, *, session: ChatSession, title: str) -> ChatSession:
        session.title = title
        session.updated_at = datetime.now(UTC)
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)
        return session

    async def list_messages(
        self, *, session_id: UUID, offset: int, limit: int
    ) -> tuple[list[ChatMessage], int]:
        base_stmt = select(ChatMessage).where(ChatMessage.session_id == session_id)
        total_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int((await self.db.execute(total_stmt)).scalar_one())

        stmt = base_stmt.order_by(ChatMessage.created_at.asc()).offset(offset).limit(limit)
        messages = list((await self.db.execute(stmt)).scalars().all())
        return messages, total

    async def list_recent_messages(
        self,
        *,
        session_id: UUID,
        limit: int,
        before_message_id: UUID | None = None,
    ) -> list[ChatMessage]:
        stmt = select(ChatMessage).where(
            ChatMessage.session_id == session_id,
            or_(ChatMessage.role == "user", ChatMessage.status == "completed"),
        )

        if before_message_id is not None:
            pivot_stmt = select(ChatMessage.created_at).where(
                ChatMessage.id == before_message_id,
                ChatMessage.session_id == session_id,
            )
            pivot_created_at = (await self.db.execute(pivot_stmt)).scalar_one_or_none()
            if pivot_created_at is not None:
                stmt = stmt.where(ChatMessage.created_at < pivot_created_at)

        stmt = stmt.order_by(ChatMessage.created_at.desc()).limit(limit)
        rows = list((await self.db.execute(stmt)).scalars().all())
        rows.reverse()
        return rows

    async def get_chunk_metadata(
        self, *, document_id: UUID, chunk_indexes: list[int]
    ) -> dict[int, dict]:
        if not chunk_indexes:
            return {}

        stmt = select(ArchitectureChunk).where(
            ArchitectureChunk.document_id == document_id,
            ArchitectureChunk.chunk_index.in_(chunk_indexes),
        )
        rows = list((await self.db.execute(stmt)).scalars().all())
        metadata: dict[int, dict] = {}
        for row in rows:
            metadata[row.chunk_index] = {
                "section": row.section_title,
                "page": row.page_number,
            }
        return metadata

    async def list_document_chunks(self, *, document_id: UUID) -> list[dict]:
        stmt = (
            select(ArchitectureChunk)
            .where(ArchitectureChunk.document_id == document_id)
            .order_by(ArchitectureChunk.chunk_index.asc())
        )
        rows = list((await self.db.execute(stmt)).scalars().all())
        return [
            {
                "document_id": row.document_id,
                "chunk_index": row.chunk_index,
                "chunk_text": row.chunk_text,
                "section_title": row.section_title,
                "page_number": row.page_number,
            }
            for row in rows
        ]

    async def _increment_message_count(self, *, session_id: UUID) -> None:
        stmt = (
            update(ChatSession)
            .where(ChatSession.id == session_id)
            .values(
                message_count=ChatSession.message_count + 1,
                updated_at=datetime.now(UTC),
            )
        )
        await self.db.execute(stmt)
