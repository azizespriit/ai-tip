"""Service behavior tests for chatbot orchestration and guardrails."""

from __future__ import annotations

from datetime import UTC, datetime
import json
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.slices.chatbot.constants import MAX_CONTEXT_MESSAGES
from app.slices.chatbot.rag.types import RetrievedChunk
from app.slices.chatbot.schemas.requests import CreateSessionRequest, SendMessageRequest
from app.slices.chatbot.security import ArchitectureAccessStatus, TopicPolicyService
from app.slices.chatbot.services.chat_service import ChatbotService


class FakeRepository:
    def __init__(self) -> None:
        self.sessions: dict[UUID, SimpleNamespace] = {}
        self.messages: dict[UUID, list[SimpleNamespace]] = {}
        self.last_recent_limit: int | None = None
        self.updated_titles: list[str] = []

    def create_session(self, *, user_id: UUID, title: str | None):
        now = datetime.now(UTC)
        session = SimpleNamespace(
            id=uuid4(),
            user_id=user_id,
            title=title,
            message_count=0,
            created_at=now,
            updated_at=now,
        )
        self.sessions[session.id] = session
        self.messages[session.id] = []
        return session

    def list_sessions(self, *, user_id: UUID, offset: int, limit: int):
        user_sessions = [s for s in self.sessions.values() if s.user_id == user_id]
        return user_sessions[offset : offset + limit], len(user_sessions)

    def get_session_for_user(self, *, session_id: UUID, user_id: UUID):
        session = self.sessions.get(session_id)
        if session is None or session.user_id != user_id:
            return None
        return session

    def delete_session(self, session):
        self.sessions.pop(session.id, None)
        self.messages.pop(session.id, None)

    def create_message(
        self,
        *,
        session,
        role: str,
        content: str,
        sources_json: dict | None = None,
        token_count: int | None = None,
    ):
        now = datetime.now(UTC)
        normalized = content.strip()
        session.message_count += 1
        session.updated_at = now

        message = SimpleNamespace(
            id=uuid4(),
            session_id=session.id,
            role=role,
            content=normalized,
            sources_json=sources_json,
            token_count=token_count,
            created_at=now,
        )
        self.messages[session.id].append(message)
        return message

    def update_session_title(self, *, session, title: str):
        session.title = title
        session.updated_at = datetime.now(UTC)
        self.updated_titles.append(title)
        return session

    def list_messages(self, *, session_id: UUID, offset: int, limit: int):
        rows = self.messages.get(session_id, [])
        return rows[offset : offset + limit], len(rows)

    def list_recent_messages(
        self, *, session_id: UUID, limit: int, before_message_id: UUID | None = None
    ):
        self.last_recent_limit = limit
        rows = list(self.messages.get(session_id, []))
        if before_message_id is not None:
            rows = [message for message in rows if message.id != before_message_id]
        return rows[-limit:]

    def get_chunk_metadata(self, *, document_id: UUID, chunk_indexes: list[int]):
        return {
            index: {"section": f"Section {index}", "page": index + 1}
            for index in chunk_indexes
        }


class FakeAccessGuard:
    def __init__(
        self, *, ready: bool, document_id: UUID | None = None, reason: str | None = None
    ) -> None:
        self.ready = ready
        self.document_id = document_id
        self.reason = reason

    async def check(self, *, user_id: UUID) -> ArchitectureAccessStatus:
        return ArchitectureAccessStatus(
            ready=self.ready,
            document_id=self.document_id,
            profile_summary="Reference architecture summary",
            reason=self.reason,
        )

    @staticmethod
    def architecture_required_message() -> str:
        return "Please upload an architecture document first."


class FakeEmbeddingService:
    async def embed_query(self, question: str) -> list[float]:
        return [0.1, 0.2, 0.3]


class FakeRetrievalService:
    def __init__(self, chunks: list[RetrievedChunk] | None = None) -> None:
        self.chunks = chunks or []

    async def retrieve(
        self, *, user_id: UUID, query_vector: list[float]
    ) -> list[RetrievedChunk]:
        return list(self.chunks)


class FakeRerankService:
    def __init__(self, chunks: list[RetrievedChunk] | None = None) -> None:
        self.chunks = chunks

    async def rerank(
        self, *, query: str, chunks: list[RetrievedChunk]
    ) -> list[RetrievedChunk]:
        if self.chunks is None:
            return chunks
        return list(self.chunks)


class FakeReformulationService:
    def __init__(self, result: str | None = None) -> None:
        self.result = result
        self.history_size = 0

    async def reformulate(
        self, *, question: str, history: list[SimpleNamespace]
    ) -> str:
        self.history_size = len(history)
        return self.result or question


class FakePromptBuilder:
    def build_prompt(
        self,
        *,
        question,
        history_messages,
        retrieved_chunks,
        architecture_summary,
    ):
        return f"PROMPT::{question}"


class FakeGenerationService:
    def __init__(self, tokens: list[str] | None = None) -> None:
        self.tokens = tokens or ["The ", "DMZ ", "contains ", "a reverse proxy."]

    async def generate_text(
        self,
        *,
        prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        return "DMZ exposure analysis"

    async def stream_answer(self, *, prompt: str):
        for token in self.tokens:
            yield token


def build_service(
    *,
    repository: FakeRepository,
    access_guard: FakeAccessGuard,
    retrieval_chunks: list[RetrievedChunk] | None = None,
    reranked_chunks: list[RetrievedChunk] | None = None,
    reformulated_question: str | None = None,
):
    reformulation = FakeReformulationService(result=reformulated_question)
    prompt_builder = FakePromptBuilder()
    service = ChatbotService(
        repository=repository,
        access_guard=access_guard,
        topic_policy=TopicPolicyService(),
        embedding_service=FakeEmbeddingService(),
        retrieval_service=FakeRetrievalService(chunks=retrieval_chunks),
        rerank_service=FakeRerankService(chunks=reranked_chunks),
        reformulation_service=reformulation,
        prompt_builder=prompt_builder,
        generation_service=FakeGenerationService(),
    )
    return service, reformulation, prompt_builder


async def _collect_stream(stream) -> str:
    chunks: list[str] = []
    async for part in stream:
        chunks.append(part)
    return "".join(chunks)


def _extract_token_text(stream_payload: str) -> str:
    tokens: list[str] = []
    for line in stream_payload.splitlines():
        if not line.startswith("data: "):
            continue
        raw = line.removeprefix("data: ")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        token = parsed.get("token")
        if isinstance(token, str):
            tokens.append(token)
    return "".join(tokens)


@pytest.mark.asyncio
async def test_create_session() -> None:
    user_id = uuid4()
    repo = FakeRepository()
    service, _, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=False, reason="not_uploaded"),
    )

    response = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="SOC Chat")
    )

    assert response.title is None
    assert response.message_count == 0


@pytest.mark.asyncio
async def test_list_sessions() -> None:
    user_id = uuid4()
    other_user_id = uuid4()
    repo = FakeRepository()
    service, _, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=False, reason="not_uploaded"),
    )

    await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="A")
    )
    await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="B")
    )
    await service.create_session(
        user_id=other_user_id, payload=CreateSessionRequest(title="Other")
    )

    response = await service.list_sessions(user_id=user_id, page=1, per_page=20)

    assert response.meta.total == 2
    assert len(response.items) == 2


@pytest.mark.asyncio
async def test_delete_session() -> None:
    user_id = uuid4()
    repo = FakeRepository()
    service, _, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=False, reason="not_uploaded"),
    )

    created = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="Delete")
    )
    response = await service.delete_session(
        user_id=user_id, session_id=created.session_id
    )

    assert response.message == "Chat session deleted"
    assert created.session_id not in repo.sessions


@pytest.mark.asyncio
async def test_valid_architecture_question_with_sse_and_source_attribution() -> None:
    user_id = uuid4()
    document_id = uuid4()
    repo = FakeRepository()
    service, reformulation, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=True, document_id=document_id),
        retrieval_chunks=[
            RetrievedChunk(
                chunk_index=3,
                text="DMZ exposes HTTPS on 443.",
                retrieval_score=0.88,
                document_id=document_id,
            )
        ],
        reformulated_question="What ports are exposed on the Apache server in DMZ?",
    )

    created = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="RAG")
    )
    stream = await service.stream_session_message(
        user_id=user_id,
        session_id=created.session_id,
        payload=SendMessageRequest(content="What ports are exposed on the first one?"),
    )
    output = await _collect_stream(stream)

    assert "event: token" in output
    assert "event: sources" in output
    assert "event: done" in output
    assert reformulation.history_size <= MAX_CONTEXT_MESSAGES
    assert repo.sessions[created.session_id].title == "DMZ exposure analysis"
    saved_assistant = repo.messages[created.session_id][-1]
    assert saved_assistant.role == "assistant"
    assert saved_assistant.sources_json is not None
    assert len(saved_assistant.sources_json["sources"]) == 1


@pytest.mark.asyncio
async def test_session_title_generated_once_on_first_user_message() -> None:
    user_id = uuid4()
    document_id = uuid4()
    repo = FakeRepository()
    service, _, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=True, document_id=document_id),
        retrieval_chunks=[
            RetrievedChunk(
                chunk_index=1,
                text="DMZ chunk",
                retrieval_score=0.91,
                document_id=document_id,
            )
        ],
    )

    created = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title=None)
    )

    first_stream = await service.stream_session_message(
        user_id=user_id,
        session_id=created.session_id,
        payload=SendMessageRequest(content="What is exposed in DMZ?"),
    )
    await _collect_stream(first_stream)

    second_stream = await service.stream_session_message(
        user_id=user_id,
        session_id=created.session_id,
        payload=SendMessageRequest(content="What protocols are used?"),
    )
    await _collect_stream(second_stream)

    assert repo.updated_titles == ["DMZ exposure analysis"]


@pytest.mark.asyncio
async def test_no_architecture_uploaded_returns_helpful_message() -> None:
    user_id = uuid4()
    repo = FakeRepository()
    service, _, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=False, reason="not_uploaded"),
    )

    created = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="NoArch")
    )
    stream = await service.stream_session_message(
        user_id=user_id,
        session_id=created.session_id,
        payload=SendMessageRequest(content="Explain my DMZ servers"),
    )
    output = await _collect_stream(stream)
    text = _extract_token_text(output)

    assert "upload an architecture document" in text.lower()


@pytest.mark.asyncio
async def test_no_relevant_chunks_found_returns_fallback() -> None:
    user_id = uuid4()
    document_id = uuid4()
    repo = FakeRepository()
    service, _, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=True, document_id=document_id),
        retrieval_chunks=[],
    )

    created = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="Fallback")
    )
    stream = await service.stream_session_message(
        user_id=user_id,
        session_id=created.session_id,
        payload=SendMessageRequest(
            content="What is the trust boundary around API gateway?"
        ),
    )
    output = await _collect_stream(stream)
    text = _extract_token_text(output)

    assert "specialized in answering questions from the uploaded document context" in text.lower()


@pytest.mark.asyncio
async def test_greeting_is_accepted() -> None:
    user_id = uuid4()
    repo = FakeRepository()
    service, _, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=False, reason="not_uploaded"),
    )

    created = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="Greeting")
    )
    stream = await service.stream_session_message(
        user_id=user_id,
        session_id=created.session_id,
        payload=SendMessageRequest(content="hello"),
    )
    output = await _collect_stream(stream)
    text = _extract_token_text(output)

    assert "hello" in text.lower()


@pytest.mark.asyncio
async def test_off_topic_refusal() -> None:
    user_id = uuid4()
    repo = FakeRepository()
    service, _, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=True, document_id=uuid4()),
    )

    created = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="Refusal")
    )
    stream = await service.stream_session_message(
        user_id=user_id,
        session_id=created.session_id,
        payload=SendMessageRequest(content="What is the weather tomorrow?"),
    )
    output = await _collect_stream(stream)
    text = _extract_token_text(output)

    assert "specialized in answering questions from the uploaded document context" in text.lower()


@pytest.mark.asyncio
async def test_history_window_limited_to_three_turns() -> None:
    user_id = uuid4()
    document_id = uuid4()
    repo = FakeRepository()
    service, reformulation, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=True, document_id=document_id),
        retrieval_chunks=[
            RetrievedChunk(
                chunk_index=1,
                text="Chunk text",
                retrieval_score=0.9,
                document_id=document_id,
            )
        ],
    )

    created = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="History")
    )
    session = repo.sessions[created.session_id]
    for idx in range(10):
        role = "user" if idx % 2 == 0 else "assistant"
        repo.create_message(session=session, role=role, content=f"message {idx}")

    stream = await service.stream_session_message(
        user_id=user_id,
        session_id=created.session_id,
        payload=SendMessageRequest(content="What ports are exposed?"),
    )
    await _collect_stream(stream)

    assert repo.last_recent_limit == MAX_CONTEXT_MESSAGES
    assert reformulation.history_size <= MAX_CONTEXT_MESSAGES


@pytest.mark.asyncio
async def test_multiple_sessions_isolation() -> None:
    user_id = uuid4()
    document_id = uuid4()
    repo = FakeRepository()
    service, _, _ = build_service(
        repository=repo,
        access_guard=FakeAccessGuard(ready=True, document_id=document_id),
        retrieval_chunks=[
            RetrievedChunk(
                chunk_index=1,
                text="Chunk text",
                retrieval_score=0.9,
                document_id=document_id,
            )
        ],
    )

    first = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="First")
    )
    second = await service.create_session(
        user_id=user_id, payload=CreateSessionRequest(title="Second")
    )

    stream = await service.stream_session_message(
        user_id=user_id,
        session_id=first.session_id,
        payload=SendMessageRequest(content="What is in DMZ?"),
    )
    await _collect_stream(stream)

    assert len(repo.messages[first.session_id]) >= 2
    assert len(repo.messages[second.session_id]) == 0
