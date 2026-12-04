"""Data models for chatbot RAG pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID


@dataclass(slots=True)
class RetrievedChunk:
    chunk_index: int
    text: str
    retrieval_score: float
    lexical_score: float | None = None
    fusion_score: float | None = None
    rerank_score: float | None = None
    section: str | None = None
    page: int | None = None
    document_id: UUID | None = None

    def to_source(self) -> dict:
        return {
            "chunk_index": self.chunk_index,
            "section": self.section,
            "page": self.page,
            "document_id": str(self.document_id) if self.document_id else None,
            "retrieval_score": self.retrieval_score,
            "lexical_score": self.lexical_score,
            "fusion_score": self.fusion_score,
            "rerank_score": self.rerank_score,
        }


@dataclass(slots=True)
class RetrievalPack:
    expanded_queries: list[str] = field(default_factory=list)
    dense_hits: list[RetrievedChunk] = field(default_factory=list)
    lexical_hits: list[RetrievedChunk] = field(default_factory=list)
    fused_hits: list[RetrievedChunk] = field(default_factory=list)
    selected_hits: list[RetrievedChunk] = field(default_factory=list)
