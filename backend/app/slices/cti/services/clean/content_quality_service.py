"""Quality-signal computation and usability decisions for Stage-2."""

from __future__ import annotations

from dataclasses import dataclass
import re


USABILITY_USABLE = "usable"
USABILITY_DEGRADED = "degraded"
USABILITY_REJECTED = "rejected"

_WORD_RE = re.compile(r"\b[\w-]+\b", re.UNICODE)
_CTI_KEYWORDS = {
    "cve",
    "exploit",
    "ransomware",
    "malware",
    "phishing",
    "apt",
    "ioc",
    "command-and-control",
    "zero-day",
    "vulnerability",
}
_BOILERPLATE_MARKERS = {
    "cookie",
    "privacy policy",
    "subscribe",
    "sign up",
    "all rights reserved",
}


@dataclass(slots=True)
class ContentQualitySignals:
    word_count: int
    paragraph_count: int
    is_probably_truncated: bool
    is_probably_boilerplate: bool
    cti_keyword_density: float


class ContentQualityService:
    def compute(self, cleaned_text: str) -> ContentQualitySignals:
        text = (cleaned_text or "").strip()
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        words = [w.lower() for w in _WORD_RE.findall(text)]

        word_count = len(words)
        paragraph_count = len(paragraphs)
        is_probably_truncated = self._is_probably_truncated(text, word_count)
        is_probably_boilerplate = self._is_probably_boilerplate(text)
        cti_hits = sum(1 for word in words if word in _CTI_KEYWORDS)
        density = (cti_hits / word_count) if word_count else 0.0

        return ContentQualitySignals(
            word_count=word_count,
            paragraph_count=paragraph_count,
            is_probably_truncated=is_probably_truncated,
            is_probably_boilerplate=is_probably_boilerplate,
            cti_keyword_density=density,
        )

    def decide_usability(self, signals: ContentQualitySignals, *, content_kind: str | None = None) -> str:
        if signals.word_count >= 150 and signals.paragraph_count >= 3 and not signals.is_probably_truncated:
            return USABILITY_USABLE
        if signals.word_count >= 80 and not signals.is_probably_boilerplate:
            return USABILITY_DEGRADED
        # RSS summaries from feeds behind CDNs are intentionally short.
        # Accept them as degraded when they have enough content to extract IOCs/entities.
        if content_kind == "rss_summary_only" and signals.word_count >= 30 and not signals.is_probably_boilerplate:
            return USABILITY_DEGRADED
        return USABILITY_REJECTED

    def _is_probably_truncated(self, text: str, word_count: int) -> bool:
        lowered = text.lower()
        if word_count < 40:
            return True
        if lowered.endswith(("...", "\u2026")):
            return True
        trunc_markers = ("read more", "continue reading", "click to expand")
        return any(marker in lowered for marker in trunc_markers)

    def _is_probably_boilerplate(self, text: str) -> bool:
        lowered = text.lower()
        hits = sum(1 for marker in _BOILERPLATE_MARKERS if marker in lowered)
        return hits >= 2
