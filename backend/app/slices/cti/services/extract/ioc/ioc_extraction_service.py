"""Regex-first IOC candidate extraction with span tracking."""

from __future__ import annotations

from dataclasses import dataclass

from app.slices.cti.enums import IocType
from app.slices.cti.services.extract.ioc.ioc_pattern_registry import IocPatternRegistry


@dataclass(slots=True)
class IocCandidate:
    """Raw IOC match before normalisation/validation."""

    ioc_type: IocType
    value: str
    context: str | None
    span_start: int
    span_end: int
    extraction_method: str = "regex"
    confidence: float | None = None


class IocExtractionService:
    """Scans text with IOC regex patterns and returns raw candidates."""

    def __init__(
        self,
        *,
        pattern_registry: IocPatternRegistry,
        context_window: int = 100,
    ) -> None:
        self.registry = pattern_registry
        self.context_window = context_window

    def extract(self, text: str) -> list[IocCandidate]:
        if not text or not text.strip():
            return []

        candidates: list[IocCandidate] = []
        seen: set[tuple[IocType, str]] = set()

        for ioc_type in IocType:
            pattern = self.registry.get_pattern(ioc_type)
            if pattern is None:
                continue
            for match in pattern.finditer(text):
                value = match.group(0).strip()
                key = (ioc_type, value.lower())
                if key in seen:
                    continue
                seen.add(key)
                candidates.append(
                    IocCandidate(
                        ioc_type=ioc_type,
                        value=value,
                        context=self._extract_context(text, match.start(), match.end()),
                        span_start=match.start(),
                        span_end=match.end(),
                        confidence=self.registry.get_confidence(ioc_type),
                    )
                )
        return candidates

    def _extract_context(self, text: str, start: int, end: int) -> str:
        left = max(0, start - self.context_window)
        right = min(len(text), end + self.context_window)
        return text[left:right].strip()
