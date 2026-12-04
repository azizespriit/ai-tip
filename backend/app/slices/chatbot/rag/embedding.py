"""Query embedding service using a shared sentence-transformer."""

from __future__ import annotations

import asyncio
from threading import Lock
from time import perf_counter

import structlog
import torch
from sentence_transformers import SentenceTransformer

from app.core.common.exceptions import DependencyUnavailableError
from app.core.config import settings
from app.core.device import release_torch_memory, resolve_device

logger = structlog.get_logger(__name__)


class QueryEmbeddingService:
    _model: SentenceTransformer | None = None
    _lock = Lock()

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.llm_embedding_model or "BAAI/bge-m3"

    async def warmup(self) -> None:
        await asyncio.to_thread(self._get_model)

    async def embed_query(self, question: str) -> list[float]:
        normalized = question.strip()
        if not normalized:
            return []
        try:
            t0 = perf_counter()
            result = await asyncio.to_thread(self._embed, normalized)
            elapsed_ms = int((perf_counter() - t0) * 1000)
            logger.debug(
                "rag_embedding_done",
                query_preview=normalized[:120],
                vector_dim=len(result),
                elapsed_ms=elapsed_ms,
            )
            return result
        except Exception as exc:  # noqa: BLE001
            raise DependencyUnavailableError(detail="Embedding service unavailable. Try again later.") from exc

    def _embed(self, question: str) -> list[float]:
        try:
            model = self._get_model()
            vector = model.encode([question], normalize_embeddings=True)[0]
            return [float(value) for value in vector.tolist()]
        finally:
            if settings.release_after_inference:
                self._release_after_inference()

    def _get_model(self) -> SentenceTransformer:
        if QueryEmbeddingService._model is None:
            with QueryEmbeddingService._lock:
                if QueryEmbeddingService._model is None:
                    device = resolve_device()
                    dtype = torch.float16 if device == "cuda" else torch.float32
                    logger.info("embedding_model_device", device=device, dtype=str(dtype), model=self.model_name)
                    QueryEmbeddingService._model = SentenceTransformer(
                        self.model_name, device=device, model_kwargs={"dtype": dtype},
                    )
        return QueryEmbeddingService._model

    @classmethod
    def _release_after_inference(cls) -> None:
        with cls._lock:
            cls._model = None
        release_torch_memory()
