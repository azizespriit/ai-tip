"""Stage-5 indexing metadata persistence.

Writes embedding provenance (model, hash, version, dimension,
timestamps) to the article record after a successful Qdrant upsert.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.slices.cti.dto.embed_dto import Stage5IndexingMetadata
from app.slices.cti.models import CtiArticle
from app.slices.cti.repositories import ArticleRepository


class Stage5PersistenceService:
    """Persists indexing metadata on the article row."""

    def __init__(self, *, article_repository: ArticleRepository) -> None:
        self._articles = article_repository

    def persist_indexing_metadata(
        self,
        *,
        article: CtiArticle,
        metadata: Stage5IndexingMetadata,
        commit: bool = True,
    ) -> None:
        """Write embedding provenance to the article and mark it embedded."""
        self._articles.mark_embedded(
            article,
            qdrant_point_id=metadata.qdrant_point_id,
            embedding_model=metadata.embedding_model,
            embedding_text_hash=metadata.embedding_text_hash,
            embedding_text_version=metadata.embedding_text_version,
            vector_dimension=metadata.vector_dimension,
            last_indexed_at=datetime.now(UTC),
            commit=commit,
        )
