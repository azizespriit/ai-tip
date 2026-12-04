"""SMET scoring — aggregate per-technique evidence from retrieval candidates."""

from __future__ import annotations

from dataclasses import dataclass, field

import structlog

from .smet_retrieval_service import RetrievalCandidate

logger = structlog.get_logger(__name__)


@dataclass(slots=True)
class _TechniqueAccumulator:
    technique_id: str
    technique_name: str
    max_similarity: float = 0.0
    sentence_texts: list[str] = field(default_factory=list)
    span_count: int = 0

    def add(self, candidate: RetrievalCandidate) -> None:
        if candidate.similarity > self.max_similarity:
            self.max_similarity = candidate.similarity
        if candidate.sentence_text not in self.sentence_texts:
            self.sentence_texts.append(candidate.sentence_text)
        self.span_count += 1


@dataclass(slots=True, frozen=True)
class SmetScore:
    """Aggregated SMET score for a single technique."""

    technique_id: str
    technique_name: str
    confidence: float
    evidence_snippets: list[str]
    supporting_span_count: int


class SmetScoringService:
    """Aggregate retrieval candidates → per-technique confidence.

    Scoring rule:
    * ``confidence = max_similarity`` (the best single-sentence signal).
    * ``evidence_snippets`` = the unique sentences that matched (capped).
    * ``supporting_span_count`` = total matched sentence slots.
    """

    def __init__(self, *, max_evidence_snippets: int = 5) -> None:
        self.max_evidence_snippets = max_evidence_snippets

    def score(self, candidates: list[RetrievalCandidate]) -> list[SmetScore]:
        if not candidates:
            return []

        accumulators: dict[str, _TechniqueAccumulator] = {}
        for c in candidates:
            acc = accumulators.get(c.technique_id)
            if acc is None:
                acc = _TechniqueAccumulator(
                    technique_id=c.technique_id,
                    technique_name=c.technique_name,
                )
                accumulators[c.technique_id] = acc
            acc.add(c)

        scores = [
            SmetScore(
                technique_id=acc.technique_id,
                technique_name=acc.technique_name,
                confidence=round(acc.max_similarity, 4),
                evidence_snippets=acc.sentence_texts[: self.max_evidence_snippets],
                supporting_span_count=acc.span_count,
            )
            for acc in accumulators.values()
        ]

        # highest confidence first
        scores.sort(key=lambda s: s.confidence, reverse=True)
        return scores
