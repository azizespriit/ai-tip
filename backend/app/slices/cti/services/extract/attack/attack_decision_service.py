"""ATT&CK decision service — choose mapping method per technique."""

from __future__ import annotations

import structlog

from app.slices.cti.enums import AttackMappingMethod
from app.slices.cti.dto.extract_dto import AttackMappingRecord
from .attack_evidence_service import AttackEvidenceService, EvidenceSpan
from .smet_scoring_service import SmetScore

logger = structlog.get_logger(__name__)


class AttackDecisionService:
    """Decide a final :class:`AttackMappingMethod` for each technique.

    Precedence:
    1. **smet_semantic** — SMET confidence ≥ ``min_semantic_confidence``.
    2. **keyword_evidence** — keyword evidence exists AND SMET confidence
       ≥ ``min_keyword_confidence`` (lower bar, but needs keyword proof).
    3. **keyword_fallback** — keyword evidence exists with no SMET signal.
    4. Techniques below all thresholds are dropped.
    """

    def __init__(
        self,
        *,
        min_semantic_confidence: float = 0.45,
        min_keyword_confidence: float = 0.30,
        source_model: str = "jackaduma/SecBERT",
        attack_version: str = "",
    ) -> None:
        self.min_semantic_confidence = min_semantic_confidence
        self.min_keyword_confidence = min_keyword_confidence
        self.source_model = source_model
        self.attack_version = attack_version

    def decide(
        self,
        smet_scores: list[SmetScore],
        keyword_spans: list[EvidenceSpan],
    ) -> list[AttackMappingRecord]:
        """Merge SMET + keyword signals into final mapping records."""
        # Index keyword evidence by technique_id
        kw_by_tech: dict[str, list[EvidenceSpan]] = {}
        for span in keyword_spans:
            kw_by_tech.setdefault(span.technique_id, []).append(span)

        # Process SMET-scored techniques
        seen_ids: set[str] = set()
        records: list[AttackMappingRecord] = []

        for score in smet_scores:
            kw_spans = kw_by_tech.get(score.technique_id, [])
            kw_snippets = [s.snippet for s in kw_spans]

            if score.confidence >= self.min_semantic_confidence:
                records.append(self._build_record(
                    score,
                    method=AttackMappingMethod.SMET_SEMANTIC,
                    extra_evidence=kw_snippets,
                ))
                seen_ids.add(score.technique_id)
            elif kw_spans and score.confidence >= self.min_keyword_confidence:
                records.append(self._build_record(
                    score,
                    method=AttackMappingMethod.KEYWORD_EVIDENCE,
                    extra_evidence=kw_snippets,
                ))
                seen_ids.add(score.technique_id)

        # Keyword-only fallback for techniques not captured by SMET
        for tech_id, spans in kw_by_tech.items():
            if tech_id in seen_ids:
                continue
            best_span = spans[0]
            records.append(
                AttackMappingRecord(
                    technique_id=tech_id,
                    technique_name=best_span.technique_name,
                    mapping_method=AttackMappingMethod.KEYWORD_FALLBACK,
                    confidence=0.25,
                    matched_keyword=best_span.keyword,
                    evidence_snippets=[s.snippet for s in spans[:5]],
                    supporting_span_count=len(spans),
                    source_model="keyword",
                    attack_version=self.attack_version,
                )
            )

        # Sort by confidence descending
        records.sort(key=lambda r: r.confidence, reverse=True)
        return records

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _build_record(
        self,
        score: SmetScore,
        *,
        method: AttackMappingMethod,
        extra_evidence: list[str],
    ) -> AttackMappingRecord:
        evidence = list(score.evidence_snippets)
        for snippet in extra_evidence:
            if snippet not in evidence:
                evidence.append(snippet)
        return AttackMappingRecord(
            technique_id=score.technique_id,
            technique_name=score.technique_name,
            mapping_method=method,
            confidence=score.confidence,
            evidence_snippets=evidence[:8],
            supporting_span_count=score.supporting_span_count,
            source_model=self.source_model,
            attack_version=self.attack_version,
        )
