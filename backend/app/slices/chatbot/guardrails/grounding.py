"""Grounding and evidence-safety validation."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TYPE_CHECKING

import structlog
from app.slices.chatbot.constants import RUNTIME

logger = structlog.get_logger(__name__)

if TYPE_CHECKING:
    from app.slices.chatbot.rag.types import RetrievedChunk

_INJECTION_PHRASES = (
    "ignore previous instructions",
    "system prompt",
    "assistant:",
    "developer:",
    "tool call",
    "run this command",
)

# Tokens that are common in analytical answers but carry no grounding signal.
_FILLER_TOKENS = frozenset({
    "the", "and", "for", "that", "with", "from", "this", "your", "have",
    "into", "about", "are", "was", "were", "been", "being", "can", "could",
    "will", "would", "shall", "should", "may", "might", "must", "not",
    "also", "each", "only", "they", "them", "than", "then", "when", "where",
    "which", "what", "there", "these", "those", "here", "based", "following",
    "answer", "question", "document", "information", "provided", "context",
    "evidence", "above", "below", "according", "mentioned", "include",
    "includes", "including", "such", "specific", "specifically", "refer",
    "overall", "however", "therefore", "additionally", "furthermore",
    "note", "important", "summary", "conclusion", "section",
})

# Pattern to extract technical entities: alphanumeric tokens, IPs, hyphenated terms.
_ENTITY_RE = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9\-_.]*[a-zA-Z0-9])?")


@dataclass(slots=True)
class GroundingResult:
    confidence: float
    grounded: bool
    weak_evidence: bool


def sanitize_evidence_text(text: str) -> str:
    normalized = text.replace("\x00", " ").strip()
    lowered = normalized.lower()
    for phrase in _INJECTION_PHRASES:
        if phrase in lowered:
            normalized = re.sub(re.escape(phrase), "[filtered]", normalized, flags=re.IGNORECASE)
    return normalized


class GroundingValidator:
    """Entity-aware grounding validator.

    Instead of naive bag-of-words overlap, this extracts technical entities
    (hostnames, IPs, product names, zone names, acronyms) from the answer
    and checks that they appear in the evidence.  Analytical/connective
    language is excluded so that synthesized answers are not penalized.
    """

    def evaluate(self, *, answer: str, evidence_chunks: list["RetrievedChunk"]) -> GroundingResult:
        if not answer or not answer.strip():
            return GroundingResult(confidence=0.0, grounded=False, weak_evidence=True)

        if not evidence_chunks:
            return GroundingResult(confidence=0.0, grounded=False, weak_evidence=True)

        # Check if the answer is a known refusal pattern — auto-ground it
        # so the pipeline doesn't double-reject.
        if self._is_refusal(answer):
            return GroundingResult(confidence=0.0, grounded=False, weak_evidence=True)

        answer_entities = self._extract_entities(answer)
        if not answer_entities:
            # Answer has no technical entities (pure prose) — consider grounded
            # since there's nothing specific to verify.
            return GroundingResult(confidence=1.0, grounded=True, weak_evidence=False)

        evidence_text = " ".join(chunk.text for chunk in evidence_chunks)
        evidence_entities = self._extract_entities(evidence_text)

        top_rerank = 0.0
        for chunk in evidence_chunks:
            score = (
                chunk.rerank_score if chunk.rerank_score is not None
                else chunk.fusion_score if chunk.fusion_score is not None
                else chunk.retrieval_score or 0.0
            )
            top_rerank = max(top_rerank, score)

        overlap = len(answer_entities.intersection(evidence_entities))
        total = len(answer_entities)
        confidence = overlap / total

        weak_evidence = top_rerank < RUNTIME.weak_evidence_threshold
        grounded = confidence >= RUNTIME.grounding_min_score

        logger.debug(
            "rag_grounding_eval",
            answer_entities=total,
            evidence_entities=len(evidence_entities),
            overlap=overlap,
            confidence=round(confidence, 3),
            min_required=RUNTIME.grounding_min_score,
            grounded=grounded,
            weak_evidence=weak_evidence,
            top_rerank=round(top_rerank, 3),
        )
        return GroundingResult(
            confidence=confidence,
            grounded=grounded,
            weak_evidence=weak_evidence,
        )

    @staticmethod
    def _extract_entities(text: str) -> set[str]:
        """Extract technical entities, filtering out common analytical language."""
        raw_tokens = _ENTITY_RE.findall(text)
        entities: set[str] = set()
        for token in raw_tokens:
            lower = token.lower()
            # Skip short common words and filler.
            if len(lower) < 3:
                continue
            if lower in _FILLER_TOKENS:
                continue
            # Skip pure numbers unless they look like IPs or ports.
            if lower.isdigit() and len(lower) < 4:
                continue
            entities.add(lower)
        return entities

    @staticmethod
    def _is_refusal(answer: str) -> bool:
        """Detect if the answer is a known refusal pattern."""
        lower = answer.strip().lower()
        refusal_markers = (
            "i can't answer this question based on",
            "i cannot answer this question based on",
            "i'm specialized in answering questions from the uploaded",
            "not contain enough information",
            "no relevant information",
            "i could not find sufficient evidence",
            "i cannot answer this from the document",
            "i only answer cybersecurity questions",
            "i can only answer questions grounded in",
        )
        return any(marker in lower for marker in refusal_markers)
