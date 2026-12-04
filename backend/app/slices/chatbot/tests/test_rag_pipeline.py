"""Focused tests for RAG helper services."""

from __future__ import annotations

import pytest

from app.slices.chatbot.rag.prompt_builder import PromptBuilderService
from app.slices.chatbot.rag.reformulation import QueryReformulationService
from app.slices.chatbot.rag.types import RetrievedChunk


@pytest.mark.asyncio
async def test_reformulation_returns_original_without_history() -> None:
    service = QueryReformulationService()
    question = "What ports are exposed?"

    result = await service.reformulate(question=question, history=[])

    assert result == question


def test_prompt_builder_includes_evidence_and_question() -> None:
    builder = PromptBuilderService()
    prompt = builder.build_prompt(
        question="What services are exposed in DMZ?",
        history_messages=[],
        retrieved_chunks=[
            RetrievedChunk(
                chunk_index=2,
                text="DMZ exposes HTTPS on 443.",
                retrieval_score=0.81,
                rerank_score=0.66,
                section="DMZ",
                page=3,
            )
        ],
        architecture_summary="SOC architecture with DMZ and internal segments.",
    )

    assert "What services are exposed in DMZ?" in prompt
    assert "DMZ exposes HTTPS on 443." in prompt
    assert "SOC architecture with DMZ and internal segments." in prompt
