"""Client wrapper around shared Qdrant connection for CTI operations."""

from __future__ import annotations

from qdrant_client import models as qmodels

from app.core.infrastructure.vector.qdrant_client import qdrant_client


class CtiQdrantClient:
    def ensure_collection(self, *, collection_name: str, vector_size: int) -> None:
        try:
            qdrant_client.get_collection(collection_name=collection_name)
        except Exception:  # noqa: BLE001
            qdrant_client.create_collection(
                collection_name=collection_name,
                vectors_config=qmodels.VectorParams(size=vector_size, distance=qmodels.Distance.COSINE),
            )

    def get_collection_info(self, *, collection_name: str) -> dict | None:
        """Return basic collection metadata or ``None`` if it does not exist."""
        try:
            info = qdrant_client.get_collection(collection_name=collection_name)
            vector_size: int | None = None
            cfg = getattr(info, "config", None)
            params = getattr(cfg, "params", None) if cfg else None
            vectors_config = getattr(params, "vectors", None) if params else None
            if isinstance(vectors_config, qmodels.VectorParams):
                vector_size = vectors_config.size
            elif isinstance(vectors_config, dict):
                first = next(iter(vectors_config.values()), None)
                if isinstance(first, qmodels.VectorParams):
                    vector_size = first.size
            return {"vector_size": vector_size, "points_count": getattr(info, "points_count", None)}
        except Exception:  # noqa: BLE001
            return None

    def upsert_point(
        self,
        *,
        collection_name: str,
        point_id: str,
        vector: list[float],
        payload: dict,
    ) -> None:
        qdrant_client.upsert(
            collection_name=collection_name,
            wait=True,
            points=[
                qmodels.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            ],
        )
