"""Deterministic Stage-5 embedding input preparation (no chunking for MVP)."""

from __future__ import annotations

import re

from app.slices.cti.services.embed.embedding_retry_service import TerminalEmbeddingError

_INLINE_SPACE_RE = re.compile(r"[ \t]+")
_BLANK_RE = re.compile(r"\n{3,}")


class EmbeddingInputPreparationService:
    """Prepares cleaned editorial text for Stage-5 embedding."""

    def prepare(self, *, cleaned_content: str | None) -> str:
        if not cleaned_content or not cleaned_content.strip():
            raise TerminalEmbeddingError("stage5:cleaned_content_missing")

        normalized_lines = []
        for raw_line in cleaned_content.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            line = _INLINE_SPACE_RE.sub(" ", raw_line).strip()
            if line:
                normalized_lines.append(line)

        prepared = "\n\n".join(normalized_lines)
        prepared = _BLANK_RE.sub("\n\n", prepared).strip()
        if not prepared:
            raise TerminalEmbeddingError("stage5:cleaned_content_empty_after_prepare")
        return prepared
