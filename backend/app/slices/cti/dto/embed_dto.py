"""Stage-5 embed / index data-transfer objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.slices.cti.enums import Stage5Decision


# ---------------------------------------------------------------------------
# Embedding text result — output of EmbeddingTextBuilderService
# ---------------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class EmbeddingTextResult:
    """Deterministic composed text ready for the embedding model."""

    text: str
    text_hash: str  # SHA-256 hex of *text*
    text_version: str  # config-driven version tag, e.g. "v1"
    char_count: int
    sections_included: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Stage 5 process result — typed return from the orchestrator
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class Stage5ProcessResult:
    """Typed return from ``Stage5EmbedPipelineService._process()``."""

    decision: Stage5Decision
    article_id: str
    qdrant_point_id: str | None = None
    embedding_model: str | None = None
    embedding_text_hash: str | None = None
    vector_dimension: int | None = None
    skip_reason: str | None = None
    error_message: str | None = None


# ---------------------------------------------------------------------------
# Indexing metadata — written to the article record after successful embed
# ---------------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class Stage5IndexingMetadata:
    """Provenance recorded after a successful Qdrant upsert."""

    article_id: str
    qdrant_point_id: str
    embedding_model: str
    embedding_text_hash: str
    embedding_text_version: str
    vector_dimension: int
    indexed_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
