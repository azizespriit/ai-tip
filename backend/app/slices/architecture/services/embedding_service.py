"""Embedding and Qdrant upsert for architecture chunks."""

from __future__ import annotations

from uuid import NAMESPACE_URL, uuid5

from qdrant_client import models as qmodels

from app.core.config import settings
from app.core.embedding.shared_embedder import get_shared_embedder, release_shared_embedder
from app.core.infrastructure.vector.qdrant_client import qdrant_client


def embed_and_upsert(*, user_id: str, document_id: str, chunks: list[dict]) -> dict[int, str]:
    try:
        embedder = get_shared_embedder()
        texts = [chunk["chunk_text"] for chunk in chunks]
        vectors = embedder.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        vectors_as_lists = vectors.tolist() if hasattr(vectors, "tolist") else vectors

        collection_name = f"arch_{user_id}"
        vector_size = len(vectors_as_lists[0])

        try:
            qdrant_client.get_collection(collection_name=collection_name)
        except Exception:  # noqa: BLE001
            qdrant_client.create_collection(
                collection_name=collection_name,
                vectors_config=qmodels.VectorParams(size=vector_size, distance=qmodels.Distance.COSINE),
            )

        points: list[qmodels.PointStruct] = []
        point_ids_by_chunk_index: dict[int, str] = {}
        for idx, chunk in enumerate(chunks):
            chunk_index = int(chunk["chunk_index"])
            point_id = build_qdrant_point_id(document_id=document_id, chunk_index=chunk_index)
            payload = {
                "document_id": document_id,
                "chunk_index": chunk_index,
                "text": chunk["chunk_text"],
                "token_count": int(chunk["token_count"]),
            }
            points.append(
                qmodels.PointStruct(
                    id=point_id,
                    vector=vectors_as_lists[idx],
                    payload=payload,
                )
            )
            point_ids_by_chunk_index[chunk_index] = point_id

        qdrant_client.upsert(collection_name=collection_name, wait=True, points=points)
        return point_ids_by_chunk_index
    finally:
        if settings.release_after_inference:
            release_shared_embedder()


def build_qdrant_point_id(*, document_id: str, chunk_index: int) -> str:
    namespace_value = f"architecture-chunk:{document_id}:{chunk_index}"
    return str(uuid5(NAMESPACE_URL, namespace_value))
