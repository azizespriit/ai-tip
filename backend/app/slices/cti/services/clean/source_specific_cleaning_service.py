"""Optional source-specific cleanup hooks for Stage-2."""

from __future__ import annotations

import re

_RSS_BOILERPLATE_RE = re.compile(
    r"\n*The post\s+.*?\s+appeared first on\s+.*?\.$",
    re.DOTALL,
)


class SourceSpecificCleaningService:
    def apply(self, *, source_name: str, content: str) -> str:
        content = _RSS_BOILERPLATE_RE.sub("", content).strip()
        return content
