"""SecureBERT-based threat entity extraction with chunking and span merge."""

from __future__ import annotations

import structlog

from app.slices.cti.clients.securebert_client import SecureBertClient
from app.slices.cti.dto.extract_dto import EntityRecord
from app.slices.cti.enums import EntityStatus
from app.slices.cti.services.extract.entity.entity_chunking_service import EntityChunkingService
from app.slices.cti.services.extract.entity.entity_fallback_service import ThreatEntityFallbackService
from app.slices.cti.services.extract.entity.entity_normalization_service import EntityNormalizationService
from app.slices.cti.services.extract.entity.entity_span_merge_service import EntitySpanMergeService

logger = structlog.get_logger(__name__)


class ThreatEntityExtractionService:
    """Chunks text → runs SecureBERT NER per chunk → merges spans → normalises.

    Falls back to deterministic regex extraction if the model is unavailable
    or returns no results.
    """

    def __init__(
        self,
        *,
        securebert_client: SecureBertClient,
        chunking_service: EntityChunkingService,
        span_merge_service: EntitySpanMergeService,
        normalization_service: EntityNormalizationService,
        fallback_service: ThreatEntityFallbackService,
        confidence_threshold: float = 0.7,
        review_threshold: float = 0.85,
    ) -> None:
        self.client = securebert_client
        self.chunking = chunking_service
        self.merger = span_merge_service
        self.normalizer = normalization_service
        self.fallback = fallback_service
        self.confidence_threshold = confidence_threshold
        self.review_threshold = review_threshold

    def extract(self, text: str) -> list[EntityRecord]:
        if not text or not text.strip():
            return []

        chunks = self.chunking.chunk(text)

        try:
            chunk_texts = [c.text for c in chunks]
            batch_results = self.client.batch_extract(chunk_texts)
            chunk_results = [
                (chunk.offset, entities)
                for chunk, entities in zip(chunks, batch_results)
            ]
        except Exception:  # noqa: BLE001
            logger.warning("securebert_batch_extract_failed", chunk_count=len(chunks))
            chunk_results = []

        if not chunk_results:
            logger.info("entity_extraction_using_fallback")
            return self.fallback.extract(text)

        merged = self.merger.merge(chunk_results)
        if not merged:
            return self.fallback.extract(text)

        records: list[EntityRecord] = []
        seen: set[str] = set()
        for span in merged:
            if span.score < self.confidence_threshold:
                continue

            entity_type = self.normalizer.map_entity_type(span.entity_group)
            if entity_type is None:
                continue

            normalized = self.normalizer.normalize_value(span.value)
            if not normalized or self.normalizer.is_noise(normalized):
                continue
            dedup_key = f"{entity_type.value}:{normalized.lower()}"
            if dedup_key in seen:
                continue
            seen.add(dedup_key)

            status = (
                EntityStatus.ACCEPTED
                if span.score >= self.review_threshold
                else EntityStatus.NEEDS_REVIEW
            )

            evidence = text[max(0, span.start - 50) : min(len(text), span.end + 50)].strip()

            records.append(
                EntityRecord(
                    entity_type=entity_type,
                    value=normalized,
                    normalized_value=normalized,
                    confidence=span.score,
                    extraction_model=self.client.model_name,
                    status=status,
                    evidence_text=evidence,
                    span_start=span.start,
                    span_end=span.end,
                )
            )

        if not records:
            return self.fallback.extract(text)
        return records
