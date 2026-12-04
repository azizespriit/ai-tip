"""Derive canonical title / summary / analysis_text from cleaned content."""

from __future__ import annotations

import re

_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+", re.UNICODE)
_WORD_RE = re.compile(r"\b[\w-]+\b", re.UNICODE)


class CanonicalTextService:
    """Extract canonical text fields from the cleaned editorial body."""

    def derive_title(self, cleaned_text: str, raw_title: str | None) -> str | None:
        if raw_title and raw_title.strip():
            return raw_title.strip()[:512]
        first_line = (cleaned_text or "").strip().split("\n", 1)[0].strip()
        return first_line[:512] if first_line else None

    def derive_summary(self, cleaned_text: str, raw_summary: str | None, *, max_sentences: int = 3) -> str | None:
        if raw_summary and len(_WORD_RE.findall(raw_summary)) >= 10:
            return raw_summary.strip()[:2000]
        sentences = _SENTENCE_RE.split((cleaned_text or "").strip())
        selected = [s.strip() for s in sentences[:max_sentences] if s.strip()]
        return " ".join(selected)[:2000] if selected else None

    def derive_analysis_text(self, cleaned_text: str) -> str | None:
        text = (cleaned_text or "").strip()
        return text if text else None
