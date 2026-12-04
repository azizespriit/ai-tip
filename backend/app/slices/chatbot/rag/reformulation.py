"""Query reformulation and expansion for advanced retrieval."""

from __future__ import annotations

import re
from typing import Any

import structlog

from app.core.common.exceptions import DependencyUnavailableError
from app.slices.chatbot.constants import RUNTIME
from app.slices.chatbot.infrastructure import OllamaClient
from app.slices.chatbot.prompts.reformulation import REFORMULATION_PROMPT

logger = structlog.get_logger(__name__)


class QueryReformulationService:
    def __init__(self, client: OllamaClient | None = None) -> None:
        self.client = client

    async def reformulate(self, *, question: str, history: list[Any]) -> str:
        normalized_question = question.strip()
        if not normalized_question or not history:
            return normalized_question

        prompt = REFORMULATION_PROMPT.format(
            history=self._format_history(history),
            question=normalized_question,
        )
        if self.client is None:
            return normalized_question
        try:
            reformulated = await self.client.generate_text(
                prompt=prompt,
                temperature=0.1,
                max_tokens=100,
                think=False,
            )
            candidate = " ".join(reformulated.split()).strip()
            result = candidate or normalized_question
            logger.debug(
                "rag_reformulation_done",
                original=normalized_question[:120],
                reformulated=result[:120],
                changed=result != normalized_question,
            )
            return result
        except DependencyUnavailableError:
            logger.warning("chatbot_reformulation_unavailable")
            return normalized_question

    def expand_queries(self, *, question: str, reformulated: str) -> list[str]:
        normalized = self._normalize(question)
        standalone = self._normalize(reformulated) if reformulated else normalized
        queries = [standalone]
        if standalone != normalized:
            queries.append(normalized)

        # Extract key terms from the question and build a focused
        # keyword query instead of appending generic domain noise.
        tokens = standalone.split()
        key_terms = [token for token in tokens if len(token) > 3][:8]
        if key_terms:
            queries.append(" ".join(key_terms))

        deduped: list[str] = []
        seen: set[str] = set()
        for value in queries:
            compact = " ".join(value.split())
            if not compact or compact in seen:
                continue
            seen.add(compact)
            deduped.append(compact)
            if len(deduped) >= RUNTIME.query_expansion_count + 1:
                break
        logger.debug(
            "rag_query_expansion_done",
            count=len(deduped),
            queries=deduped,
        )
        return deduped

    @staticmethod
    def _format_history(history: list[Any]) -> str:
        lines: list[str] = []
        for message in history:
            role = getattr(message, "role", None)
            content = getattr(message, "content", None)
            if not isinstance(role, str) or not isinstance(content, str):
                continue
            stripped = content.strip()
            if not stripped:
                continue
            role_label = "User" if role == "user" else "Assistant"
            lines.append(f"{role_label}: {stripped}")
        return "\n".join(lines)

    @staticmethod
    def _normalize(text: str) -> str:
        cleaned = re.sub(r"[^\w\s\-:/.]", " ", text.lower())
        return " ".join(cleaned.split())
