"""Prompt assembly and context packing for grounded answering."""

from __future__ import annotations

import re
from typing import Any

from app.slices.chatbot.constants import RUNTIME
from app.slices.chatbot.guardrails.grounding import sanitize_evidence_text
from app.slices.chatbot.prompts.answer import ANSWER_PROMPT
from app.slices.chatbot.rag.types import RetrievedChunk


class PromptBuilderService:
    def build_prompt(
        self,
        *,
        question: str,
        history_messages: list[Any],
        retrieved_chunks: list[RetrievedChunk],
        architecture_summary: str | None,
    ) -> str:
        history_text = self._build_history(history_messages)
        evidence_text = self._build_evidence(retrieved_chunks)
        summary = architecture_summary or "No architecture summary available."

        return ANSWER_PROMPT.format(
            architecture_summary=self._truncate(summary, 200),
            history=self._truncate(history_text, RUNTIME.history_max_words),
            evidence=self._truncate(evidence_text, RUNTIME.context_max_words),
            question=self._truncate(question.strip(), RUNTIME.question_max_words),
        )

    def pack_context(self, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        selected: list[RetrievedChunk] = []
        seen_signatures: list[set[str]] = []
        words_budget = RUNTIME.context_max_words
        consumed = 0

        for chunk in chunks:
            text = sanitize_evidence_text(chunk.text)
            words = text.split()
            if not words:
                continue
            signature = self._signature(text)
            if any(self._jaccard(signature, existing) >= 0.8 for existing in seen_signatures):
                continue

            chunk_word_count = len(words)
            if consumed + chunk_word_count > words_budget:
                remaining = words_budget - consumed
                if remaining <= 80:
                    break
                chunk.text = " ".join(words[:remaining])
                consumed = words_budget
            else:
                consumed += chunk_word_count
                chunk.text = text

            selected.append(chunk)
            seen_signatures.append(signature)
            if consumed >= words_budget:
                break
        return selected

    def _build_history(self, history_messages: list[Any]) -> str:
        lines: list[str] = []
        for message in history_messages:
            role = getattr(message, "role", "")
            content = getattr(message, "content", "")
            if not isinstance(content, str) or not content.strip():
                continue
            role_label = "User" if role == "user" else "Assistant"
            lines.append(f"{role_label}: {content.strip()}")
        return "\n".join(lines)

    def _build_evidence(self, chunks: list[RetrievedChunk]) -> str:
        lines: list[str] = []
        for idx, chunk in enumerate(chunks, start=1):
            section = chunk.section or "Unknown section"
            page = f"page {chunk.page}" if chunk.page is not None else ""
            header = f"[Source {idx}: {section}"
            if page:
                header += f", {page}"
            header += "]"
            lines.append(f"{header}\n{chunk.text.strip()}")
        return "\n\n".join(lines)

    @staticmethod
    def _truncate(text: str, max_words: int) -> str:
        words = text.split()
        if len(words) <= max_words:
            return text
        return " ".join(words[:max_words])

    @staticmethod
    def _signature(text: str) -> set[str]:
        tokens = re.findall(r"[a-z0-9\-_]{3,}", text.lower())
        return set(tokens[:160])

    @staticmethod
    def _jaccard(a: set[str], b: set[str]) -> float:
        if not a or not b:
            return 0.0
        return len(a.intersection(b)) / len(a.union(b))
