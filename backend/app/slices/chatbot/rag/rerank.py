"""Cross-encoder reranking with explicit fallback policy."""

from __future__ import annotations

import asyncio
from threading import Lock

import torch
from sentence_transformers import CrossEncoder
import structlog

from app.core.common.exceptions import DependencyUnavailableError
from app.core.config import settings
from app.core.device import release_torch_memory, resolve_device
from app.slices.chatbot.constants import RUNTIME
from app.slices.chatbot.rag.types import RetrievedChunk

logger = structlog.get_logger(__name__)


class RerankService:
    _model: CrossEncoder | None = None
    _lock = Lock()

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.llm_reranker_model

    async def warmup(self) -> None:
        await asyncio.to_thread(self._get_model)

    async def rerank(
        self,
        *,
        query: str,
        chunks: list[RetrievedChunk],
    ) -> list[RetrievedChunk]:
        if not chunks:
            return []

        pairs = [(query, chunk.text) for chunk in chunks]
        try:
            raw_scores = await asyncio.to_thread(self._predict, pairs)
        except Exception as exc:  # noqa: BLE001
            logger.warning("rerank_unavailable", error=str(exc))
            raise DependencyUnavailableError(
                detail="Reranking service unavailable. Try again later."
            ) from exc

        reranked: list[RetrievedChunk] = []
        for chunk, score in zip(chunks, raw_scores, strict=False):
            float_score = float(score)
            chunk.rerank_score = float_score
            if float_score >= RUNTIME.rerank_score_threshold:
                reranked.append(chunk)

        all_scores = [(c.chunk_index, round(c.rerank_score or 0.0, 3)) for c in chunks]
        logger.debug(
            "rag_rerank_scores",
            threshold=RUNTIME.rerank_score_threshold,
            all_scores=all_scores,
            passed=len(reranked),
        )

        reranked.sort(key=lambda item: item.rerank_score or 0.0, reverse=True)

        if not reranked and chunks:
            logger.info("rerank_all_rejected", count=len(chunks))

        return reranked[: RUNTIME.rerank_top_k]

    def _predict(self, pairs: list[tuple[str, str]]) -> list[float]:
        try:
            model = self._get_model()
            # predict() returns raw logits; apply sigmoid to get [0, 1] probabilities.
            raw_scores = model.predict(pairs, apply_softmax=False)
            probabilities = torch.sigmoid(torch.tensor(raw_scores)).tolist()
            if not isinstance(probabilities, list):
                probabilities = [probabilities]
            logger.debug("rerank_raw_vs_sigmoid", raw=[round(float(s), 4) for s in raw_scores], sigmoid=[round(float(s), 4) for s in probabilities])
            return [float(score) for score in probabilities]
        finally:
            if settings.release_after_inference:
                self._release_after_inference()

    def _get_model(self) -> CrossEncoder:
        if RerankService._model is None:
            with RerankService._lock:
                if RerankService._model is None:
                    try:
                        device = resolve_device()
                        dtype = torch.float16 if device == "cuda" else torch.float32
                        logger.info("rerank_model_device", device=device, dtype=str(dtype), model=self.model_name)
                        RerankService._model = CrossEncoder(
                            self.model_name,
                            device=device,
                            max_length=512,
                            trust_remote_code=True,
                            model_kwargs={"dtype": dtype},
                        )
                    except Exception as exc:  # noqa: BLE001
                        raise DependencyUnavailableError(detail="Reranker service unavailable. Try again later.") from exc
        return RerankService._model

    @classmethod
    def _release_after_inference(cls) -> None:
        with cls._lock:
            cls._model = None
        release_torch_memory()
