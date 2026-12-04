"""Hybrid retrieval service (dense + lexical + fusion)."""

from __future__ import annotations

import asyncio
import math
import re
from uuid import UUID

import structlog
from qdrant_client.http import exceptions as qdrant_exceptions

from app.core.common.exceptions import DependencyUnavailableError
from app.core.infrastructure.vector.qdrant_client import qdrant_client
from app.slices.chatbot.constants import RUNTIME
from app.slices.chatbot.rag.types import RetrievedChunk

logger = structlog.get_logger(__name__)


class RetrievalService:
    async def dense_retrieve(
        self,
        *,
        user_id: UUID,
        query_vector: list[float],
        top_k: int | None = None,
        document_id: UUID | None = None,
    ) -> list[RetrievedChunk]:
        if not query_vector:
            return []

        collection_name = f"arch_{user_id}"
        limit = top_k or RUNTIME.dense_top_k

        # Build optional Qdrant filter to scope results to a single document.
        query_filter = None
        if document_id is not None:
            from qdrant_client.http.models import FieldCondition, Filter, MatchValue

            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=str(document_id)),
                    )
                ]
            )

        try:
            results = await asyncio.to_thread(
                qdrant_client.search,
                collection_name=collection_name,
                query_vector=query_vector,
                query_filter=query_filter,
                limit=limit,
                score_threshold=RUNTIME.dense_score_threshold,
                with_payload=True,
            )
        except (
            qdrant_exceptions.UnexpectedResponse,
            qdrant_exceptions.ResponseHandlingException,
        ) as exc:
            raise DependencyUnavailableError(
                detail="Search service unavailable. Try again later."
            ) from exc
        except Exception as exc:  # noqa: BLE001
            raise DependencyUnavailableError(
                detail="Search service unavailable. Try again later."
            ) from exc

        chunks: list[RetrievedChunk] = []
        for point in results:
            payload = point.payload or {}
            text = payload.get("text")
            chunk_index = payload.get("chunk_index")
            if not isinstance(text, str) or not text.strip():
                continue
            if not isinstance(chunk_index, int):
                continue

            document_id: UUID | None = None
            raw_document_id = payload.get("document_id")
            if isinstance(raw_document_id, str):
                try:
                    document_id = UUID(raw_document_id)
                except ValueError:
                    document_id = None

            chunks.append(
                RetrievedChunk(
                    chunk_index=chunk_index,
                    text=text,
                    retrieval_score=float(point.score),
                    document_id=document_id,
                )
            )
        logger.debug(
            "rag_dense_retrieve_done",
            hits=len(chunks),
            scores=[round(c.retrieval_score, 3) for c in chunks],
        )
        return chunks

    def lexical_retrieve(
        self,
        *,
        query: str,
        chunk_rows: list[dict],
        top_k: int | None = None,
    ) -> list[RetrievedChunk]:
        tokens = self._tokenize(query)
        if not tokens:
            return []
        token_set = set(tokens)
        hits: list[RetrievedChunk] = []
        for row in chunk_rows:
            text = str(row.get("chunk_text") or "").strip()
            if not text:
                continue
            text_tokens = self._tokenize(text)
            if not text_tokens:
                continue
            overlap = token_set.intersection(text_tokens)
            if not overlap:
                continue

            # BM25-lite style score: overlap weighted by token rarity proxy.
            lexical_score = sum(1.0 / (1.0 + math.log1p(text_tokens.count(token))) for token in overlap)
            hits.append(
                RetrievedChunk(
                    chunk_index=int(row["chunk_index"]),
                    text=text,
                    retrieval_score=0.0,
                    lexical_score=float(lexical_score),
                    section=row.get("section_title"),
                    page=row.get("page_number"),
                    document_id=row.get("document_id"),
                )
            )

        hits.sort(key=lambda item: item.lexical_score or 0.0, reverse=True)
        result = hits[: (top_k or RUNTIME.lexical_top_k)]
        logger.debug(
            "rag_lexical_retrieve_done",
            hits=len(result),
            scores=[round(h.lexical_score or 0.0, 3) for h in result],
        )
        return result

    def fuse_ranked(
        self,
        *,
        dense_hits: list[RetrievedChunk],
        lexical_hits: list[RetrievedChunk],
    ) -> list[RetrievedChunk]:
        # Reciprocal Rank Fusion.
        k = 60
        fused: dict[int, RetrievedChunk] = {}
        rank_score: dict[int, float] = {}

        for rank, chunk in enumerate(dense_hits, start=1):
            rank_score[chunk.chunk_index] = rank_score.get(chunk.chunk_index, 0.0) + 1.0 / (k + rank)
            if chunk.chunk_index not in fused:
                fused[chunk.chunk_index] = chunk

        for rank, chunk in enumerate(lexical_hits, start=1):
            rank_score[chunk.chunk_index] = rank_score.get(chunk.chunk_index, 0.0) + 1.0 / (k + rank)
            if chunk.chunk_index in fused:
                existing = fused[chunk.chunk_index]
                existing.lexical_score = chunk.lexical_score
                existing.section = existing.section or chunk.section
                existing.page = existing.page if existing.page is not None else chunk.page
            else:
                fused[chunk.chunk_index] = chunk

        fused_list = list(fused.values())
        for chunk in fused_list:
            chunk.fusion_score = rank_score.get(chunk.chunk_index, 0.0)
        fused_list.sort(key=lambda item: item.fusion_score or 0.0, reverse=True)
        logger.debug(
            "rag_fusion_done",
            total=len(fused_list),
            top_scores=[round(c.fusion_score or 0.0, 4) for c in fused_list[:5]],
        )
        return fused_list[: RUNTIME.fusion_top_k]

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r"[a-z0-9\-_]{3,}", text.lower())
