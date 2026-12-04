"""Sentence splitting and context enrichment for SMET retrieval."""

from __future__ import annotations

import re
from dataclasses import dataclass

import structlog

logger = structlog.get_logger(__name__)

_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")


@dataclass(slots=True, frozen=True)
class ScoredSentence:
    """A sentence extracted from the article with positional metadata."""

    text: str
    start: int
    end: int
    index: int


class SmetSentenceService:
    """Split article text into sentences for per-sentence SMET embedding.

    Sentences shorter than *min_chars* are merged with the previous one to
    avoid very short fragments that produce low-quality embeddings.
    """

    def __init__(self, *, min_chars: int = 30) -> None:
        self.min_chars = min_chars

    def split(self, text: str) -> list[ScoredSentence]:
        if not text or not text.strip():
            return []

        raw_parts = _SENTENCE_RE.split(text.strip())
        merged: list[str] = []
        for part in raw_parts:
            part = part.strip()
            if not part:
                continue
            if merged and len(part) < self.min_chars:
                merged[-1] = merged[-1] + " " + part
            else:
                merged.append(part)

        sentences: list[ScoredSentence] = []
        offset = 0
        for idx, s in enumerate(merged):
            start = text.find(s, offset)
            if start == -1:
                start = offset
            end = start + len(s)
            sentences.append(ScoredSentence(text=s, start=start, end=end, index=idx))
            offset = end

        return sentences
