"""Orchestration service for chatbot sessions and high-quality RAG streaming."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import UTC, datetime
from time import perf_counter
from typing import AsyncIterator
from uuid import UUID, uuid4

import structlog
from sqlalchemy.exc import IntegrityError

from app.core.common.exceptions import DependencyUnavailableError, NotFoundError, ValidationAppError
from app.core.config import settings
from app.core.db.session import AsyncSessionLocal
from app.slices.chatbot.models import ChatSession
from app.slices.chatbot.constants import (
    REFUSAL_MESSAGES,
    RUNTIME,
    EvidencePolicy,
    RefusalCode,
    ReasoningMode,
    EVIDENCE_POLICIES,
)
from app.slices.chatbot.guardrails import GroundingValidator
from app.slices.chatbot.prompts.session_title import SESSION_TITLE_PROMPT
from app.slices.chatbot.rag import (
    AnswerGenerationService,
    PromptBuilderService,
    QueryEmbeddingService,
    QueryReformulationService,
    RerankService,
    RetrievalPack,
    RetrievalService,
    RetrievedChunk,
)
from app.slices.chatbot.repository import ChatbotRepository
from app.slices.chatbot.schemas.requests import CreateSessionRequest, SendMessageRequest
from app.slices.chatbot.schemas.responses import (
    ChatMessageListResponse,
    ChatSessionListResponse,
    ChatSessionResponse,
    DeleteSessionResponse,
)
from app.slices.chatbot.security import (
    ArchitectureAccessGuard,
    TopicPolicyService,
)
from app.slices.chatbot.security.topic_policy import TopicDecision, TopicClassification
from app.slices.chatbot.services.session_service import ChatSessionService
from app.slices.chatbot.streaming import (
    SSE_HEARTBEAT,
    iter_text_tokens,
    sse_done_event,
    sse_error_event,
    sse_metadata_event,
    sse_refusal_event,
    sse_sources_event,
    sse_start_event,
    sse_status_event,
    sse_token_event,
)
from app.slices.chatbot.telemetry import ChatbotMetrics, stage_span

logger = structlog.get_logger(__name__)


class ChatbotService:
    _session_locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
    _session_locks_guard = asyncio.Lock()

    def __init__(
        self,
        *,
        repository: ChatbotRepository,
        access_guard: ArchitectureAccessGuard,
        topic_policy: TopicPolicyService,
        embedding_service: QueryEmbeddingService,
        retrieval_service: RetrievalService,
        rerank_service: RerankService,
        reformulation_service: QueryReformulationService,
        prompt_builder: PromptBuilderService,
        generation_service: AnswerGenerationService,
        grounding_validator: GroundingValidator | None = None,
    ) -> None:
        self.repository = repository
        self.access_guard = access_guard
        self.topic_policy = topic_policy
        self.embedding_service = embedding_service
        self.retrieval_service = retrieval_service
        self.rerank_service = rerank_service
        self.reformulation_service = reformulation_service
        self.prompt_builder = prompt_builder
        self.generation_service = generation_service
        self.grounding_validator = grounding_validator or GroundingValidator()
        self.session_service = ChatSessionService(repository)

    async def create_session(
        self, *, user_id: UUID, payload: CreateSessionRequest
    ) -> ChatSessionResponse:
        # Bind session to the user's current ready document.
        access = await self.access_guard.check(user_id=user_id)
        document_id = access.document_id if access.ready else None
        return await self.session_service.create_session(
            user_id=user_id, title=payload.title, document_id=document_id,
        )

    async def list_sessions(
        self, *, user_id: UUID, page: int, per_page: int
    ) -> ChatSessionListResponse:
        return await self.session_service.list_sessions(user_id=user_id, page=page, per_page=per_page)

    async def delete_session(
        self, *, user_id: UUID, session_id: UUID
    ) -> DeleteSessionResponse:
        return await self.session_service.delete_session(user_id=user_id, session_id=session_id)

    async def list_messages(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
        page: int,
        per_page: int,
    ) -> ChatMessageListResponse:
        return await self.session_service.list_messages(
            user_id=user_id,
            session_id=session_id,
            page=page,
            per_page=per_page,
        )

    async def dependency_health(self) -> dict:
        status = {
            "embedding": "healthy",
            "reranker": "healthy",
            "llm": "healthy",
        }
        try:
            await self.embedding_service.warmup()
        except Exception:  # noqa: BLE001
            status["embedding"] = "unhealthy"

        try:
            await self.rerank_service.warmup()
        except Exception:  # noqa: BLE001
            status["reranker"] = "unhealthy"

        try:
            _ = await self.generation_service.generate_text(
                prompt="Return OK",
                temperature=0.0,
                max_tokens=4,
                think=False,
            )
        except Exception:  # noqa: BLE001
            status["llm"] = "unhealthy"
        return status

    def telemetry_snapshot(self) -> dict:
        return ChatbotMetrics.snapshot()

    async def stream_session_message(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
        payload: SendMessageRequest,
    ) -> AsyncIterator[str]:
        question = payload.content.strip()
        if not question:
            raise ValidationAppError(detail="Question cannot be empty", error_code="CHAT_EMPTY_QUESTION")

        session = await self.repository.get_session_for_user(session_id=session_id, user_id=user_id)
        if session is None:
            raise NotFoundError(detail="Chat session not found", error_code="CHAT_SESSION_NOT_FOUND")

        lock = await self._get_session_lock(session_id)
        async with lock:
            return await self._stream_session_message_locked(
                user_id=user_id,
                session=session,
                payload=payload,
            )

    async def _stream_session_message_locked(
        self,
        *,
        user_id: UUID,
        session,
        payload: SendMessageRequest,
    ) -> AsyncIterator[str]:
        question = payload.content.strip()
        idempotency_key = (payload.idempotency_key or "").strip() or None
        if idempotency_key:
            existing_user = await self.repository.get_user_message_by_idempotency(
                session_id=session.id,
                idempotency_key=idempotency_key,
            )
            if existing_user is not None:
                existing_assistant = await self.repository.get_assistant_message_for_user_message(
                    session_id=session.id,
                    user_message_id=existing_user.id,
                )
                if existing_assistant and existing_assistant.status == "completed":
                    sources = self._extract_sources(existing_assistant.sources_json)
                    return self._stream_cached_response(
                        run_id=existing_assistant.run_id,
                        content=existing_assistant.content,
                        sources=sources,
                        latency_ms=existing_assistant.latency_ms or 0,
                    )

        started_at = perf_counter()
        run_id = uuid4()
        title_needs_generation = not bool(session.title and session.title.strip())

        with stage_span("persist_user_message", run_id=str(run_id), session_id=str(session.id)):
            try:
                user_message = await self.repository.create_user_message(
                    session=session,
                    content=question,
                    idempotency_key=idempotency_key,
                )
                await self.repository.db.commit()
            except IntegrityError:
                await self.repository.db.rollback()
                if not idempotency_key:
                    raise
                existing_user = await self.repository.get_user_message_by_idempotency(
                    session_id=session.id,
                    idempotency_key=idempotency_key,
                )
                if existing_user is None:
                    raise
                existing_assistant = await self.repository.get_assistant_message_for_user_message(
                    session_id=session.id,
                    user_message_id=existing_user.id,
                )
                if existing_assistant and existing_assistant.status == "completed":
                    sources = self._extract_sources(existing_assistant.sources_json)
                    return self._stream_cached_response(
                        run_id=existing_assistant.run_id,
                        content=existing_assistant.content,
                        sources=sources,
                        latency_ms=existing_assistant.latency_ms or 0,
                    )
                user_message = existing_user

        if title_needs_generation:
            # Fire-and-forget: generate title in background so it doesn't
            # block the SSE stream.  The title appears on next session list
            # refresh which the frontend already triggers after stream ends.
            asyncio.create_task(
                self._update_session_title_bg(
                    session_id=session.id, question=question, run_id=run_id,
                )
            )

        history = await self.repository.list_recent_messages(
            session_id=session.id,
            limit=RUNTIME.max_context_messages,
            before_message_id=user_message.id,
        )

        intent = self.topic_policy.classify_strict(message=question)
        access = await self.access_guard.check(user_id=user_id)
        logger.info(
            "chatbot_topic_decision",
            run_id=str(run_id),
            session_id=str(session.id),
            classification=intent.classification.value,
            refusal_code=intent.refusal_code,
            reasoning_mode=intent.reasoning_mode.value,
            confidence=intent.confidence,
            reason=intent.reason,
        )

        if intent.is_greeting:
            ChatbotMetrics.incr("intent_greeting")
            response_text = self.topic_policy.greeting_response(message=question, has_architecture=access.ready)
            return await self._stream_static_response(
                session=session,
                run_id=run_id,
                content=response_text,
                started_at=started_at,
                sources=[],
                metadata={
                    "classification": intent.classification.value,
                    "confidence": intent.confidence,
                },
            )

        if intent.is_refused:
            ChatbotMetrics.incr(f"refusal_{intent.refusal_code}")
            return await self._stream_refusal_response(
                session=session,
                run_id=run_id,
                refusal_code=intent.refusal_code or RefusalCode.NOT_DOCUMENT_RELATED,
                started_at=started_at,
            )

        if not access.ready:
            ChatbotMetrics.incr("intent_architecture_not_ready")
            return await self._stream_static_response(
                session=session,
                run_id=run_id,
                content=self.access_guard.architecture_required_message(),
                started_at=started_at,
                sources=[],
                metadata={"reason": access.reason},
            )

        # Stale session document check — refuse if the document changed
        # since the session was created.
        if (
            session.document_id is not None
            and access.document_id is not None
            and session.document_id != access.document_id
        ):
            ChatbotMetrics.incr(f"refusal_{RefusalCode.STALE_SESSION_DOCUMENT}")
            return await self._stream_refusal_response(
                session=session,
                run_id=run_id,
                refusal_code=RefusalCode.STALE_SESSION_DOCUMENT,
                started_at=started_at,
            )

        # Return the streaming generator immediately so FastAPI can send
        # the HTTP 200 + SSE headers while the RAG pipeline executes.
        # The frontend receives progress events during each stage instead
        # of waiting for the whole pipeline to finish.
        return self._stream_rag_pipeline(
            user_id=user_id,
            session=session,
            run_id=run_id,
            question=question,
            history=history,
            topic_decision=intent,
            access=access,
            started_at=started_at,
        )

    # ------------------------------------------------------------------
    # RAG pipeline executed inside the SSE generator so the HTTP 200
    # response is sent immediately and the frontend receives progress
    # events during each stage.
    # ------------------------------------------------------------------

    def _stream_rag_pipeline(
        self,
        *,
        user_id: UUID,
        session,
        run_id: UUID,
        question: str,
        history: list,
        topic_decision: TopicDecision,
        access,
        started_at: float,
    ) -> AsyncIterator[str]:

        async def stream() -> AsyncIterator[str]:
            yield sse_start_event(run_id=str(run_id))
            yield sse_metadata_event(reasoning_mode=topic_decision.reasoning_mode.value)

            assistant_message = None
            reasoning_mode = topic_decision.reasoning_mode
            evidence_policy = EVIDENCE_POLICIES[reasoning_mode]

            try:
                # ── Reformulation ──
                yield sse_status_event(stage="reformulation")
                retrieval_pack = RetrievalPack()
                with stage_span("query_reformulation", run_id=str(run_id), session_id=str(session.id)):
                    reformulated = await self.reformulation_service.reformulate(
                        question=question, history=history,
                    )
                    expanded_queries = self.reformulation_service.expand_queries(
                        question=question, reformulated=reformulated,
                    )
                    retrieval_pack.expanded_queries = expanded_queries

                # ── Hybrid retrieval ──
                yield sse_status_event(stage="retrieval")
                yield SSE_HEARTBEAT
                with stage_span("hybrid_retrieval", run_id=str(run_id), session_id=str(session.id)):
                    dense_hits = await self._run_dense_multiquery(
                        user_id=user_id, queries=expanded_queries,
                        document_id=access.document_id,
                    )
                    retrieval_pack.dense_hits = dense_hits
                    lexical_hits: list[RetrievedChunk] = []
                    if access.document_id is not None:
                        chunk_rows = await self.repository.list_document_chunks(
                            document_id=access.document_id,
                        )
                        lexical_union: dict[int, RetrievedChunk] = {}
                        for query in expanded_queries:
                            for hit in self.retrieval_service.lexical_retrieve(
                                query=query, chunk_rows=chunk_rows,
                            ):
                                existing = lexical_union.get(hit.chunk_index)
                                if existing is None or (hit.lexical_score or 0.0) > (existing.lexical_score or 0.0):
                                    lexical_union[hit.chunk_index] = hit
                        lexical_hits = sorted(
                            lexical_union.values(),
                            key=lambda item: item.lexical_score or 0.0,
                            reverse=True,
                        )[: RUNTIME.lexical_top_k]
                    retrieval_pack.lexical_hits = lexical_hits
                    retrieval_pack.fused_hits = self.retrieval_service.fuse_ranked(
                        dense_hits=dense_hits,
                        lexical_hits=lexical_hits,
                    )

                if access.document_id is not None and retrieval_pack.fused_hits:
                    await self._attach_chunk_metadata(
                        document_id=access.document_id,
                        chunks=retrieval_pack.fused_hits,
                    )

                # ── Reranking ──
                yield sse_status_event(stage="reranking")
                yield SSE_HEARTBEAT
                with stage_span("rerank", run_id=str(run_id), session_id=str(session.id)):
                    reranked = await self.rerank_service.rerank(
                        query=reformulated,
                        chunks=retrieval_pack.fused_hits,
                    )
                    selected = self.prompt_builder.pack_context(reranked)
                    retrieval_pack.selected_hits = selected

                # ── Evidence threshold enforcement (no fallback) ──
                if not retrieval_pack.selected_hits:
                    ChatbotMetrics.incr(f"refusal_{RefusalCode.INSUFFICIENT_EVIDENCE}")
                    async for evt in self._emit_refusal_in_stream(
                        session=session,
                        run_id=run_id,
                        refusal_code=RefusalCode.INSUFFICIENT_EVIDENCE,
                        started_at=started_at,
                        reasoning_mode=reasoning_mode.value,
                    ):
                        yield evt
                    return

                if not self._passes_evidence_policy(
                    selected=retrieval_pack.selected_hits, policy=evidence_policy,
                ):
                    ChatbotMetrics.incr(f"refusal_{RefusalCode.INSUFFICIENT_EVIDENCE}")
                    async for evt in self._emit_refusal_in_stream(
                        session=session,
                        run_id=run_id,
                        refusal_code=RefusalCode.INSUFFICIENT_EVIDENCE,
                        started_at=started_at,
                        reasoning_mode=reasoning_mode.value,
                    ):
                        yield evt
                    return

                # ── Build prompt ──
                prompt = self.prompt_builder.build_prompt(
                    question=question,
                    history_messages=history,
                    retrieved_chunks=retrieval_pack.selected_hits,
                    architecture_summary=access.profile_summary,
                )
                sources = [chunk.to_source() for chunk in retrieval_pack.selected_hits]
                retrieval_trace = self._build_retrieval_trace(
                    pack=retrieval_pack, reformulated=reformulated,
                )

                assistant_message = await self.repository.create_assistant_placeholder(
                    session=session,
                    run_id=run_id,
                    model_name=settings.ollama_model,
                    metadata={
                        "classification": topic_decision.classification.value,
                        "reasoning_mode": reasoning_mode.value,
                        "reformulated_question": reformulated,
                        "expanded_queries": retrieval_pack.expanded_queries,
                    },
                )
                await self.repository.db.commit()

                # ── Generation ──
                yield sse_status_event(stage="generation")
                yield SSE_HEARTBEAT
                output_parts: list[str] = []

                with stage_span("generation", run_id=str(run_id), session_id=str(session.id)):
                    async for token in self.generation_service.stream_answer(prompt=prompt):
                        output_parts.append(token)

                answer = "".join(output_parts).strip()
                if not answer:
                    answer = REFUSAL_MESSAGES[RefusalCode.INSUFFICIENT_EVIDENCE]

                grounding = self.grounding_validator.evaluate(
                    answer=answer, evidence_chunks=retrieval_pack.selected_hits,
                )
                final_sources = sources
                if not grounding.grounded:
                    answer = REFUSAL_MESSAGES[RefusalCode.INSUFFICIENT_EVIDENCE]
                    ChatbotMetrics.incr("grounding_failures")
                    final_sources = []

                # Stream the validated answer to the user.
                output_token_count = 0
                async for token in iter_text_tokens(answer):
                    output_token_count += 1
                    yield sse_token_event(token)

                elapsed_ms = int((perf_counter() - started_at) * 1000)
                await self.repository.finalize_assistant_message(
                    message=assistant_message,
                    status="completed",
                    content=answer.strip(),
                    sources_json={
                        "sources": final_sources,
                        "reasoning_mode": reasoning_mode.value,
                        "grounding_confidence": grounding.confidence,
                    },
                    retrieval_trace_json=retrieval_trace,
                    output_tokens=max(1, output_token_count),
                    latency_ms=elapsed_ms,
                    failure_code=None,
                )
                await self.repository.db.commit()

                yield sse_sources_event(final_sources)
                yield sse_done_event(
                    tokens_used=max(1, output_token_count),
                    processing_time_ms=elapsed_ms,
                )

            except (DependencyUnavailableError, asyncio.CancelledError) as exc:
                failure_code = (
                    "CHAT_STREAM_CANCELLED"
                    if isinstance(exc, asyncio.CancelledError)
                    else exc.error_code
                )
                logger.warning("rag_pipeline_error", run_id=str(run_id), error=str(exc))
                if assistant_message is not None:
                    await self._finalize_failed_message(
                        assistant_message, failure_code=failure_code,
                    )
                yield sse_error_event(
                    code=failure_code,
                    detail="Generation interrupted before completion.",
                )
            except Exception as exc:  # noqa: BLE001
                logger.exception(
                    "rag_pipeline_failed",
                    run_id=str(run_id),
                    session_id=str(session.id),
                    error=str(exc),
                )
                if assistant_message is not None:
                    await self._finalize_failed_message(
                        assistant_message, failure_code="CHAT_STREAM_ERROR",
                    )
                yield sse_error_event(
                    code="CHAT_STREAM_ERROR",
                    detail="Unexpected generation failure.",
                )

        return stream()

    async def _emit_refusal_in_stream(
        self,
        *,
        session,
        run_id: UUID,
        refusal_code: str,
        started_at: float,
        reasoning_mode: str = "simple",
    ) -> AsyncIterator[str]:
        """Emit a refusal as SSE events inside a running generator."""
        content = REFUSAL_MESSAGES.get(refusal_code, REFUSAL_MESSAGES[RefusalCode.NOT_DOCUMENT_RELATED])
        assistant_message = await self.repository.create_assistant_placeholder(
            session=session,
            run_id=run_id,
            model_name=settings.ollama_model,
            metadata={"refusal_code": refusal_code, "reasoning_mode": reasoning_mode},
        )
        await self.repository.db.commit()

        elapsed_ms = int((perf_counter() - started_at) * 1000)
        token_count = max(1, len(content.split()))
        await self.repository.finalize_assistant_message(
            message=assistant_message,
            status="completed",
            content=content,
            sources_json={"sources": [], "refusal_code": refusal_code},
            retrieval_trace_json=None,
            output_tokens=token_count,
            latency_ms=elapsed_ms,
            failure_code=refusal_code,
        )
        await self.repository.db.commit()

        yield sse_refusal_event(refusal_code=refusal_code, detail=content)
        async for token in iter_text_tokens(content):
            yield sse_token_event(token)
        yield sse_sources_event([])
        yield sse_done_event(tokens_used=token_count, processing_time_ms=elapsed_ms)

    async def _stream_refusal_response(
        self,
        *,
        session,
        run_id: UUID,
        refusal_code: str,
        started_at: float,
    ) -> AsyncIterator[str]:
        """Return a complete refusal SSE stream (for use before the generator starts)."""
        content = REFUSAL_MESSAGES.get(refusal_code, REFUSAL_MESSAGES[RefusalCode.NOT_DOCUMENT_RELATED])
        assistant_message = await self.repository.create_assistant_placeholder(
            session=session,
            run_id=run_id,
            model_name=settings.ollama_model,
            metadata={"refusal_code": refusal_code},
        )
        await self.repository.db.commit()

        elapsed_ms = int((perf_counter() - started_at) * 1000)
        token_count = max(1, len(content.split()))
        await self.repository.finalize_assistant_message(
            message=assistant_message,
            status="completed",
            content=content,
            sources_json={"sources": [], "refusal_code": refusal_code},
            retrieval_trace_json=None,
            output_tokens=token_count,
            latency_ms=elapsed_ms,
            failure_code=refusal_code,
        )
        await self.repository.db.commit()

        async def stream() -> AsyncIterator[str]:
            yield sse_start_event(run_id=str(run_id))
            yield sse_refusal_event(refusal_code=refusal_code, detail=content)
            async for token in iter_text_tokens(content):
                yield sse_token_event(token)
            yield sse_sources_event([])
            yield sse_done_event(tokens_used=token_count, processing_time_ms=elapsed_ms)

        return stream()

    async def _emit_static_in_stream(
        self,
        *,
        session,
        run_id: UUID,
        content: str,
        started_at: float,
        sources: list[dict],
        metadata: dict,
    ) -> AsyncIterator[str]:
        """Emit a static response as SSE events (for use inside a running generator)."""
        assistant_message = await self.repository.create_assistant_placeholder(
            session=session,
            run_id=run_id,
            model_name=settings.ollama_model,
            metadata=metadata,
        )
        await self.repository.db.commit()

        normalized = content.strip()
        token_count = max(1, len(normalized.split()))
        elapsed_ms = int((perf_counter() - started_at) * 1000)
        await self.repository.finalize_assistant_message(
            message=assistant_message,
            status="completed",
            content=normalized,
            sources_json={"sources": sources, **metadata},
            retrieval_trace_json=None,
            output_tokens=token_count,
            latency_ms=elapsed_ms,
            failure_code=None,
        )
        await self.repository.db.commit()

        async for token in iter_text_tokens(normalized):
            yield sse_token_event(token)
        yield sse_sources_event(sources)
        yield sse_done_event(tokens_used=token_count, processing_time_ms=elapsed_ms)

    async def _stream_static_response(
        self,
        *,
        session,
        run_id: UUID,
        content: str,
        started_at: float,
        sources: list[dict],
        metadata: dict,
    ) -> AsyncIterator[str]:
        assistant_message = await self.repository.create_assistant_placeholder(
            session=session,
            run_id=run_id,
            model_name=settings.ollama_model,
            metadata=metadata,
        )
        await self.repository.db.commit()

        normalized = content.strip()
        token_count = max(1, len(normalized.split()))
        elapsed_ms = int((perf_counter() - started_at) * 1000)
        await self.repository.finalize_assistant_message(
            message=assistant_message,
            status="completed",
            content=normalized,
            sources_json={"sources": sources, **metadata},
            retrieval_trace_json=None,
            output_tokens=token_count,
            latency_ms=elapsed_ms,
            failure_code=None,
        )
        await self.repository.db.commit()

        async def stream() -> AsyncIterator[str]:
            yield sse_start_event(run_id=str(run_id))
            async for token in iter_text_tokens(normalized):
                yield sse_token_event(token)
            yield sse_sources_event(sources)
            yield sse_done_event(tokens_used=token_count, processing_time_ms=elapsed_ms)

        return stream()

    def _stream_cached_response(
        self,
        *,
        run_id: UUID | None,
        content: str,
        sources: list[dict],
        latency_ms: int,
    ) -> AsyncIterator[str]:
        async def stream() -> AsyncIterator[str]:
            yield sse_start_event(run_id=str(run_id or uuid4()))
            async for token in iter_text_tokens(content):
                yield sse_token_event(token)
            yield sse_sources_event(sources)
            yield sse_done_event(tokens_used=max(1, len(content.split())), processing_time_ms=latency_ms)

        return stream()

    async def _run_dense_multiquery(
        self, *, user_id: UUID, queries: list[str], document_id: UUID | None = None,
    ) -> list[RetrievedChunk]:
        merged: dict[int, RetrievedChunk] = {}
        for query in queries:
            vector = await self.embedding_service.embed_query(query)
            if not vector:
                continue
            for hit in await self.retrieval_service.dense_retrieve(
                user_id=user_id, query_vector=vector, document_id=document_id,
            ):
                existing = merged.get(hit.chunk_index)
                if existing is None or hit.retrieval_score > existing.retrieval_score:
                    merged[hit.chunk_index] = hit
        ranked = sorted(merged.values(), key=lambda item: item.retrieval_score, reverse=True)
        return ranked[: RUNTIME.dense_top_k]

    async def _attach_chunk_metadata(self, *, document_id: UUID, chunks: list[RetrievedChunk]) -> None:
        metadata = await self.repository.get_chunk_metadata(
            document_id=document_id,
            chunk_indexes=[chunk.chunk_index for chunk in chunks],
        )
        for chunk in chunks:
            chunk_meta = metadata.get(chunk.chunk_index)
            if chunk_meta is None:
                continue
            section = chunk_meta.get("section")
            page = chunk_meta.get("page")
            chunk.section = section if isinstance(section, str) else None
            chunk.page = page if isinstance(page, int) else None

    @staticmethod
    def _passes_evidence_policy(
        *, selected: list[RetrievedChunk], policy: EvidencePolicy,
    ) -> bool:
        """Check if selected evidence meets the reasoning mode's thresholds."""
        if len(selected) < policy.min_chunks:
            return False

        scores = [
            c.rerank_score for c in selected if c.rerank_score is not None
        ]
        if not scores:
            return False

        if max(scores) < policy.min_rerank_score:
            return False

        if policy.require_distinct_chunks:
            distinct_indexes = {c.chunk_index for c in selected}
            if len(distinct_indexes) < policy.min_chunks:
                return False

        if policy.min_mean_rerank is not None:
            mean_score = sum(scores) / len(scores)
            if mean_score < policy.min_mean_rerank:
                return False

        return True

    async def _finalize_failed_message(self, message, *, failure_code: str) -> None:
        """Finalize an assistant message that failed mid-stream."""
        try:
            await self.repository.finalize_assistant_message(
                message=message,
                status="failed",
                content="",
                sources_json={"sources": []},
                retrieval_trace_json=None,
                output_tokens=0,
                latency_ms=0,
                failure_code=failure_code,
            )
            await self.repository.db.commit()
        except Exception:  # noqa: BLE001
            logger.warning("finalize_failed_message_error", failure_code=failure_code)

    async def _generate_session_title(self, *, question: str) -> str:
        prompt = SESSION_TITLE_PROMPT.format(question=question.strip())
        fallback_title = self._fallback_title(question)

        try:
            candidate = await self.generation_service.generate_text(
                prompt=prompt,
                temperature=0.1,
                max_tokens=RUNTIME.session_title_max_tokens,
                think=False,
            )
        except DependencyUnavailableError:
            return fallback_title

        normalized = " ".join(candidate.split()).strip().strip('"').strip("'")
        if not normalized:
            return fallback_title
        if len(normalized) > RUNTIME.session_title_max_length:
            normalized = normalized[: RUNTIME.session_title_max_length].rstrip()
        return normalized

    async def _update_session_title_bg(
        self, *, session_id: UUID, question: str, run_id: UUID,
    ) -> None:
        """Generate and persist session title in the background.

        Uses a dedicated DB session to avoid concurrent writes on the
        main request session (which caused SAWarning flush conflicts).
        """
        try:
            generated_title = await self._generate_session_title(question=question)
            async with AsyncSessionLocal() as db:
                bg_session = await db.get(ChatSession, session_id)
                if bg_session is not None:
                    bg_session.title = generated_title
                    bg_session.updated_at = datetime.now(UTC)
                    await db.commit()
        except Exception:  # noqa: BLE001
            logger.warning("session_title_bg_failed", run_id=str(run_id))

    @staticmethod
    def _fallback_title(question: str) -> str:
        compact = " ".join(question.split()).strip()
        if not compact:
            return "Architecture chat"
        if len(compact) <= RUNTIME.session_title_max_length:
            return compact
        return f"{compact[: RUNTIME.session_title_max_length - 3].rstrip()}..."

    async def _get_session_lock(self, session_id: UUID) -> asyncio.Lock:
        key = str(session_id)
        async with self._session_locks_guard:
            lock = self._session_locks.get(key)
            if lock is None:
                lock = asyncio.Lock()
                self._session_locks[key] = lock
            return lock

    @staticmethod
    def _extract_sources(payload: dict | None) -> list[dict]:
        if not isinstance(payload, dict):
            return []
        raw = payload.get("sources")
        if not isinstance(raw, list):
            return []
        return [item for item in raw if isinstance(item, dict)]

    @staticmethod
    def _build_retrieval_trace(*, pack: RetrievalPack, reformulated: str) -> dict:
        return {
            "reformulated_question": reformulated,
            "expanded_queries": pack.expanded_queries,
            "dense_hits": [item.to_source() for item in pack.dense_hits],
            "lexical_hits": [item.to_source() for item in pack.lexical_hits],
            "fused_hits": [item.to_source() for item in pack.fused_hits],
            "selected_hits": [item.to_source() for item in pack.selected_hits],
        }
