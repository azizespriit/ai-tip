"""Keyword-based evidence extraction for ATT&CK technique mentions."""

from __future__ import annotations

import re
from dataclasses import dataclass

import structlog

from .attack_knowledge_base_service import AttackKnowledgeBaseService, AttackTechniqueEntry

logger = structlog.get_logger(__name__)


@dataclass(slots=True, frozen=True)
class EvidenceSpan:
    """A keyword evidence window around a technique mention."""

    technique_id: str
    technique_name: str
    keyword: str
    snippet: str
    start: int
    end: int


class AttackEvidenceService:
    """Scan article text for ATT&CK technique IDs and names with context.

    This provides the keyword-evidence and keyword-fallback signal used by
    :class:`AttackDecisionService` when SMET confidence is below threshold.
    """

    def __init__(
        self,
        knowledge_base: AttackKnowledgeBaseService,
        *,
        context_window: int = 120,
    ) -> None:
        self._kb = knowledge_base
        self.context_window = context_window
        self._patterns: list[tuple[re.Pattern, AttackTechniqueEntry]] = []
        self._build_patterns()

    def extract(self, text: str) -> list[EvidenceSpan]:
        if not text:
            return []

        text_lower = text.lower()
        spans: list[EvidenceSpan] = []
        seen: set[tuple[str, int]] = set()

        for pattern, tech in self._patterns:
            for m in pattern.finditer(text_lower):
                key = (tech.technique_id, m.start())
                if key in seen:
                    continue
                seen.add(key)

                ctx_start = max(0, m.start() - self.context_window)
                ctx_end = min(len(text), m.end() + self.context_window)
                snippet = text[ctx_start:ctx_end].strip()

                spans.append(
                    EvidenceSpan(
                        technique_id=tech.technique_id,
                        technique_name=tech.technique_name,
                        keyword=m.group(),
                        snippet=snippet,
                        start=m.start(),
                        end=m.end(),
                    )
                )

        return spans

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _build_patterns(self) -> None:
        for tech in self._kb.techniques:
            # Match technique ID (e.g. T1566.001)
            escaped_id = re.escape(tech.technique_id.lower())
            self._patterns.append(
                (re.compile(r"\b" + escaped_id + r"\b"), tech)
            )
            # Match technique name (word-boundary, case-insensitive via lower)
            name_lower = tech.technique_name.lower()
            if len(name_lower) >= 4:  # skip very short names to avoid noise
                escaped_name = re.escape(name_lower)
                self._patterns.append(
                    (re.compile(r"\b" + escaped_name + r"\b"), tech)
                )
