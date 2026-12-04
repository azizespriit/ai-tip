"""Client wrapper for CTI article embedding model.

Uses the process-level shared embedder so the architecture and CTI
pipelines share one bge-m3 instance instead of loading duplicates.
"""

from __future__ import annotations

from app.core.config import settings
from app.core.embedding.shared_embedder import get_shared_embedder, release_shared_embedder


class EmbeddingClient:
    """Sentence-transformer client for Stage-5 embeddings."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.llm_embedding_model or "BAAI/bge-m3"

    def embed_text(self, text: str) -> list[float]:
        normalized = text.strip()
        if not normalized:
            return []
        try:
            model = get_shared_embedder()
            vector = model.encode([normalized], normalize_embeddings=True, show_progress_bar=False)[0]
            as_list = vector.tolist() if hasattr(vector, "tolist") else vector
            return [float(value) for value in as_list]
        finally:
            if settings.release_after_inference:
                release_shared_embedder()

    def vector_dimension(self) -> int:
        model = get_shared_embedder()
        dim = model.get_sentence_embedding_dimension()
        return int(dim) if dim is not None else 0
