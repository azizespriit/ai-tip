"""Stage-5 Qdrant upsert boundary for CTI article vectors.

Collection readiness is validated once by ``QdrantCollectionService``
at pipeline init — this service only performs the upsert.
"""

from __future__ import annotations

from app.slices.cti.clients import CtiQdrantClient
from app.slices.cti.services.embed.embedding_retry_service import (
    RetryableEmbeddingError,
    TerminalEmbeddingError,
)


class QdrantUpsertService:
    def __init__(
        self,
        *,
        qdrant_client: CtiQdrantClient,
        collection_name: str = "cti_articles",
    ) -> None:
        self.qdrant_client = qdrant_client
        self.collection_name = collection_name

    def upsert(
        self,
        *,
        article_id: str,
        vector: list[float],
        payload: dict,
    ) -> str:
        if not article_id:
            raise TerminalEmbeddingError("stage5:qdrant_missing_article_id")
        if not vector:
            raise TerminalEmbeddingError("stage5:qdrant_missing_vector")

        point_id = article_id
        try:
            self.qdrant_client.upsert_point(
                collection_name=self.collection_name,
                point_id=point_id,
                vector=vector,
                payload=payload,
            )
        except TerminalEmbeddingError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise RetryableEmbeddingError(f"stage5:qdrant_upsert_error:{type(exc).__name__}") from exc

        return point_id
