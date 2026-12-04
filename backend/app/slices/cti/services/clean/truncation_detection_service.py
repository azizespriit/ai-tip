"""Truncation detection for Stage-2 quality assessment."""

from __future__ import annotations

import re

_WORD_RE = re.compile(r"\b[\w-]+\b", re.UNICODE)
_TRUNCATION_MARKERS = (
    "read more", "continue reading", "click to expand",
    "see full article", "view full post", "read the full",
)


class TruncationDetectionService:
    def detect(self, text: str) -> tuple[bool, list[str]]:
        lowered = (text or "").strip().lower()
        words = _WORD_RE.findall(lowered)
        signals: list[str] = []

        if len(words) < 40:
            signals.append("very_short_text")

        if lowered.endswith(("...", "\u2026")):
            signals.append("ellipsis_ending")

        for marker in _TRUNCATION_MARKERS:
            if marker in lowered:
                signals.append(f"marker:{marker}")

        return bool(signals), signals
