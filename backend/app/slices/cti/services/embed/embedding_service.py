"""Stage-5 embedding generation boundary."""

from __future__ import annotations

from app.slices.cti.clients import EmbeddingClient
from app.slices.cti.services.embed.embedding_retry_service import (
    RetryableEmbeddingError,
    TerminalEmbeddingError,
)


class EmbeddingService:
    def __init__(self, *, embedding_client: EmbeddingClient) -> None:
        self.embedding_client = embedding_client

    @property
    def model_name(self) -> str:
        return self.embedding_client.model_name

    def vector_dimension(self) -> int:
        return self.embedding_client.vector_dimension()

    def encode(self, *, text: str) -> list[float]:
        if not text.strip():
            raise TerminalEmbeddingError("stage5:empty_embedding_text")
        try:
            vector = self.embedding_client.embed_text(text)
        except Exception as exc:  # noqa: BLE001
            raise RetryableEmbeddingError(f"stage5:embed_model_error:{type(exc).__name__}") from exc

        if not vector:
            raise TerminalEmbeddingError("stage5:empty_embedding_vector")
        return vector
