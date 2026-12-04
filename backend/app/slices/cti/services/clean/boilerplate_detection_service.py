"""Boilerplate detection for Stage-2 quality assessment."""

from __future__ import annotations

from app.core.config import settings

_BOILERPLATE_MARKERS = (
    "cookie", "privacy policy", "subscribe", "sign up",
    "all rights reserved", "terms of service", "terms of use",
    "accept cookies", "manage preferences", "do not sell",
)


class BoilerplateDetectionService:
    def detect(self, text: str) -> tuple[float, list[str]]:
        """Return (ratio, list_of_found_markers)."""
        lowered = (text or "").strip().lower()
        found: list[str] = []
        for marker in _BOILERPLATE_MARKERS:
            if marker in lowered:
                found.append(marker)
        ratio = len(found) / max(len(_BOILERPLATE_MARKERS), 1)
        return ratio, found

    def is_boilerplate(self, text: str) -> bool:
        _, found = self.detect(text)
        return len(found) >= settings.cti_quality_boilerplate_keyword_threshold
