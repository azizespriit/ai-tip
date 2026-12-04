"""Top-level ATT&CK mapping orchestrator."""

from __future__ import annotations

import structlog

from app.slices.cti.dto.extract_dto import AttackMappingRecord
from .attack_decision_service import AttackDecisionService
from .attack_evidence_service import AttackEvidenceService
from .smet_retrieval_service import SmetRetrievalService
from .smet_scoring_service import SmetScoringService
from .smet_sentence_service import SmetSentenceService

logger = structlog.get_logger(__name__)


class AttackMappingService:
    """Orchestrate SMET semantic retrieval + keyword evidence → mapping records.

    Pipeline:
    1. Split article text into sentences.
    2. Embed sentences → retrieve top-k techniques per sentence (SMET).
    3. Aggregate SMET scores per technique.
    4. Extract keyword evidence spans from full text.
    5. Decision service merges both signals → final ``AttackMappingRecord`` list.
    """

    def __init__(
        self,
        sentence_service: SmetSentenceService,
        retrieval_service: SmetRetrievalService,
        scoring_service: SmetScoringService,
        evidence_service: AttackEvidenceService,
        decision_service: AttackDecisionService,
    ) -> None:
        self._sentence = sentence_service
        self._retrieval = retrieval_service
        self._scoring = scoring_service
        self._evidence = evidence_service
        self._decision = decision_service

    def map_techniques(self, text: str) -> list[AttackMappingRecord]:
        """Run the full ATT&CK mapping pipeline on *text*."""
        if not text or not text.strip():
            return []

        # 1. Sentence segmentation
        sentences = self._sentence.split(text)
        if not sentences:
            logger.debug("attack_mapping_no_sentences")
            return self._keyword_only_fallback(text)

        # 2. SMET retrieval (embed sentences → cosine → top-k)
        candidates = self._retrieval.retrieve(sentences)

        # 3. Score aggregation
        smet_scores = self._scoring.score(candidates)

        # 4. Keyword evidence
        keyword_spans = self._evidence.extract(text)

        # 5. Decision merge
        records = self._decision.decide(smet_scores, keyword_spans)

        logger.info(
            "attack_mapping_complete",
            sentence_count=len(sentences),
            smet_candidates=len(candidates),
            keyword_spans=len(keyword_spans),
            mapped_techniques=len(records),
        )
        return records

    def _keyword_only_fallback(self, text: str) -> list[AttackMappingRecord]:
        """When sentences are empty, run keyword evidence only."""
        keyword_spans = self._evidence.extract(text)
        return self._decision.decide([], keyword_spans)
