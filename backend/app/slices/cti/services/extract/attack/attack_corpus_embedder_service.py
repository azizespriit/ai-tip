"""Pre-compute and cache embeddings for the ATT&CK technique corpus."""

from __future__ import annotations

from threading import Lock

import numpy as np
import structlog

from app.slices.cti.clients.attack_bert_client import AttackBertClient
from .attack_knowledge_base_service import AttackKnowledgeBaseService

logger = structlog.get_logger(__name__)


class AttackCorpusEmbedderService:
    """Embeds every technique description once, then caches the matrix.

    Thread-safe: the first caller builds the cache; others wait on the lock.
    """

    def __init__(
        self,
        knowledge_base: AttackKnowledgeBaseService,
        client: AttackBertClient,
    ) -> None:
        self._kb = knowledge_base
        self._client = client
        self._embeddings: np.ndarray | None = None
        self._lock = Lock()

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def get_corpus_embeddings(self) -> np.ndarray:
        """Return shape ``(T, dim)`` where *T* = number of techniques.

        Returns ``(0, 0)`` if embedding fails.
        """
        if self._embeddings is not None:
            return self._embeddings

        with self._lock:
            if self._embeddings is not None:
                return self._embeddings

            descriptions = self._kb.descriptions()
            if not descriptions:
                logger.warning("attack_corpus_embedder_no_descriptions")
                self._embeddings = np.empty((0, 0), dtype=np.float32)
                return self._embeddings

            self._embeddings = self._client.embed_texts(descriptions)
            logger.info(
                "attack_corpus_embeddings_built",
                shape=self._embeddings.shape,
            )
            return self._embeddings

    def warmup(self) -> None:
        """Pre-build the cache (called from background warmup thread)."""
        self.get_corpus_embeddings()
