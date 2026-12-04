"""Dependency wiring for chatbot slice."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from fastapi import Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import AsyncSessionLocal
from app.slices.chatbot.guardrails import GroundingValidator
from app.slices.chatbot.infrastructure import OllamaClient, get_ollama_client
from app.slices.chatbot.repository import ArchitectureGuardRepository, ChatbotRepository
from app.slices.chatbot.rag import (
    AnswerGenerationService,
    PromptBuilderService,
    QueryEmbeddingService,
    QueryReformulationService,
    RerankService,
    RetrievalService,
)
from app.slices.chatbot.security import ArchitectureAccessGuard, TopicPolicyService
from app.slices.chatbot.services.chat_service import ChatbotService


def _ensure_chatbot_async_db_runtime() -> None:
    try:
        import greenlet  # noqa: F401
    except ModuleNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail="Chatbot async DB runtime is unavailable: install 'greenlet'.",
        ) from exc


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    _ensure_chatbot_async_db_runtime()
    async with AsyncSessionLocal() as db:
        yield db


def get_chatbot_repository(db: AsyncSession = Depends(get_db_session)) -> ChatbotRepository:
    return ChatbotRepository(db)


def get_architecture_guard_repository(
    db: AsyncSession = Depends(get_db_session),
) -> ArchitectureGuardRepository:
    return ArchitectureGuardRepository(db)


def get_topic_policy() -> TopicPolicyService:
    return TopicPolicyService()


def get_access_guard(
    repository: ArchitectureGuardRepository = Depends(get_architecture_guard_repository),
) -> ArchitectureAccessGuard:
    return ArchitectureAccessGuard(repository)


def get_embedding_service() -> QueryEmbeddingService:
    return QueryEmbeddingService()


def get_retrieval_service() -> RetrievalService:
    return RetrievalService()


def get_rerank_service() -> RerankService:
    return RerankService()


async def get_reformulation_service(
    client: OllamaClient = Depends(get_ollama_client),
) -> QueryReformulationService:
    return QueryReformulationService(client)


def get_prompt_builder() -> PromptBuilderService:
    return PromptBuilderService()


async def get_generation_service(
    client: OllamaClient = Depends(get_ollama_client),
) -> AnswerGenerationService:
    return AnswerGenerationService(client)


def get_grounding_validator() -> GroundingValidator:
    return GroundingValidator()


def get_chatbot_service(
    repository: ChatbotRepository = Depends(get_chatbot_repository),
    access_guard: ArchitectureAccessGuard = Depends(get_access_guard),
    topic_policy: TopicPolicyService = Depends(get_topic_policy),
    embedding_service: QueryEmbeddingService = Depends(get_embedding_service),
    retrieval_service: RetrievalService = Depends(get_retrieval_service),
    rerank_service: RerankService = Depends(get_rerank_service),
    reformulation_service: QueryReformulationService = Depends(get_reformulation_service),
    prompt_builder: PromptBuilderService = Depends(get_prompt_builder),
    generation_service: AnswerGenerationService = Depends(get_generation_service),
    grounding_validator: GroundingValidator = Depends(get_grounding_validator),
) -> ChatbotService:
    return ChatbotService(
        repository=repository,
        access_guard=access_guard,
        topic_policy=topic_policy,
        embedding_service=embedding_service,
        retrieval_service=retrieval_service,
        rerank_service=rerank_service,
        reformulation_service=reformulation_service,
        prompt_builder=prompt_builder,
        generation_service=generation_service,
        grounding_validator=grounding_validator,
    )
