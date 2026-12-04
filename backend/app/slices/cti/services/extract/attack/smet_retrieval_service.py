"""SMET Retrieval — embed sentences and find top-k technique candidates."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import structlog

from app.slices.cti.clients.attack_bert_client import AttackBertClient
from .attack_corpus_embedder_service import AttackCorpusEmbedderService
from .attack_knowledge_base_service import AttackKnowledgeBaseService
from .smet_sentence_service import ScoredSentence

logger = structlog.get_logger(__name__)


@dataclass(slots=True, frozen=True)
class RetrievalCandidate:
    """A technique matched to a source sentence with cosine similarity."""

    technique_index: int
    technique_id: str
    technique_name: str
    sentence_index: int
    sentence_text: str
    similarity: float


class SmetRetrievalService:
    """For each sentence, find top-k ATT&CK techniques by cosine similarity.

    The corpus embeddings are pre-computed by
    :class:`AttackCorpusEmbedderService`; this service embeds the article
    sentences at query time and runs a matrix dot-product to rank.
    """

    def __init__(
        self,
        client: AttackBertClient,
        corpus_embedder: AttackCorpusEmbedderService,
        knowledge_base: AttackKnowledgeBaseService,
        *,
        top_k: int = 5,
    ) -> None:
        self._client = client
        self._corpus_embedder = corpus_embedder
        self._kb = knowledge_base
        self.top_k = top_k

    def retrieve(self, sentences: list[ScoredSentence]) -> list[RetrievalCandidate]:
        """Return retrieval candidates across all *sentences*."""
        if not sentences:
            return []

        corpus_emb = self._corpus_embedder.get_corpus_embeddings()
        if corpus_emb.size == 0:
            logger.warning("smet_retrieval_no_corpus_embeddings")
            return []

        sentence_texts = [s.text for s in sentences]
        sentence_emb = self._client.embed_texts(sentence_texts)
        if sentence_emb.size == 0:
            logger.warning("smet_retrieval_sentence_embed_failed")
            return []

        # cosine similarity — both embeddings are already L2-normalised
        sim_matrix: np.ndarray = sentence_emb @ corpus_emb.T  # (S, T)

        candidates: list[RetrievalCandidate] = []
        techniques = self._kb.techniques

        for sent_idx, sent in enumerate(sentences):
            row = sim_matrix[sent_idx]
            top_indices = np.argsort(row)[::-1][: self.top_k]
            for tech_idx in top_indices:
                tech_idx_int = int(tech_idx)
                if tech_idx_int >= len(techniques):
                    continue
                tech = techniques[tech_idx_int]
                candidates.append(
                    RetrievalCandidate(
                        technique_index=tech_idx_int,
                        technique_id=tech.technique_id,
                        technique_name=tech.technique_name,
                        sentence_index=sent.index,
                        sentence_text=sent.text,
                        similarity=float(row[tech_idx_int]),
                    )
                )

        return candidates
