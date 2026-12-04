"""Qdrant collection lifecycle management for Stage-5.

Validates that the target collection exists and has the expected vector
dimension.  Optionally auto-creates the collection if policy allows.
Called once at pipeline init — not per-upsert.
"""

from __future__ import annotations

import structlog

from app.slices.cti.clients import CtiQdrantClient
from app.slices.cti.services.embed.embedding_retry_service import TerminalEmbeddingError

logger = structlog.get_logger(__name__)


class QdrantCollectionService:
    """Manages Qdrant collection readiness for CTI article indexing."""

    def __init__(
        self,
        *,
        qdrant_client: CtiQdrantClient,
        collection_name: str,
        expected_dimension: int,
        auto_create: bool = True,
    ) -> None:
        self._client = qdrant_client
        self._collection_name = collection_name
        self._expected_dimension = expected_dimension
        self._auto_create = auto_create

    @property
    def collection_name(self) -> str:
        return self._collection_name

    def ensure_ready(self) -> None:
        """Ensure the collection exists with the correct vector dimension.

        Raises ``TerminalEmbeddingError`` if the collection has a
        dimension mismatch or cannot be created.
        """
        try:
            info = self._client.get_collection_info(
                collection_name=self._collection_name,
            )
        except Exception:  # noqa: BLE001
            info = None

        if info is None:
            if not self._auto_create:
                raise TerminalEmbeddingError(
                    f"stage5:collection_missing:{self._collection_name}"
                )
            logger.info(
                "stage5_creating_collection",
                collection_name=self._collection_name,
                vector_size=self._expected_dimension,
            )
            self._client.ensure_collection(
                collection_name=self._collection_name,
                vector_size=self._expected_dimension,
            )
            return

        # Validate dimension
        actual_dimension = info.get("vector_size")
        if actual_dimension is not None and actual_dimension != self._expected_dimension:
            raise TerminalEmbeddingError(
                f"stage5:dimension_mismatch:"
                f"expected={self._expected_dimension},"
                f"actual={actual_dimension}"
            )

    def validate_dimension(self, vector_dimension: int) -> None:
        """Runtime check that a produced vector matches the expected size."""
        if vector_dimension != self._expected_dimension:
            raise TerminalEmbeddingError(
                f"stage5:vector_dimension_mismatch:"
                f"expected={self._expected_dimension},"
                f"got={vector_dimension}"
            )
