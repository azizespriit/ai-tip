"""Text chunking for NER models with limited context windows."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class TextChunk:
    """A text slice with its character offset into the original document."""

    text: str
    offset: int
    char_length: int


class EntityChunkingService:
    """Splits long text into overlapping character-based chunks.

    NER models like SecureBERT have a 512-token limit.  We chunk by
    approximate character count (``max_chunk_chars``) with an overlap
    region so entities at chunk boundaries are not missed.
    """

    def __init__(
        self,
        *,
        max_chunk_chars: int = 1800,
        overlap_chars: int = 200,
    ) -> None:
        self.max_chunk_chars = max_chunk_chars
        self.overlap_chars = overlap_chars

    def chunk(self, text: str) -> list[TextChunk]:
        if not text:
            return []
        length = len(text)
        if length <= self.max_chunk_chars:
            return [TextChunk(text=text, offset=0, char_length=length)]

        chunks: list[TextChunk] = []
        start = 0
        step = self.max_chunk_chars - self.overlap_chars
        while start < length:
            end = min(start + self.max_chunk_chars, length)
            chunks.append(
                TextChunk(
                    text=text[start:end],
                    offset=start,
                    char_length=end - start,
                )
            )
            if end >= length:
                break
            start += step
        return chunks
