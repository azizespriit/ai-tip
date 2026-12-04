"""Zero-shot article classification using mDeBERTa per taxonomy family."""

from __future__ import annotations

import structlog

from app.slices.cti.clients.classifier_client import ClassifierClient
from app.slices.cti.dto.extract_dto import ClassificationRecord
from app.slices.cti.enums import ClassificationFamily
from app.slices.cti.services.extract.classification.classification_fallback_service import (
    DeterministicClassifierFallbackService,
)
from app.slices.cti.services.extract.classification.classification_taxonomy_service import (
    ClassificationTaxonomyService,
)

logger = structlog.get_logger(__name__)


class ArticleClassificationService:
    """Runs zero-shot classification per taxonomy family, filters, and ranks."""

    def __init__(
        self,
        *,
        classifier_client: ClassifierClient,
        taxonomy_service: ClassificationTaxonomyService,
        fallback_service: DeterministicClassifierFallbackService,
        confidence_threshold: float = 0.5,
        top_k: int = 3,
        hypothesis_template: str = "This cybersecurity article is about {}.",
        multi_label: bool = True,
        max_input_length: int = 8000,
    ) -> None:
        self.client = classifier_client
        self.taxonomy = taxonomy_service
        self.fallback = fallback_service
        self.confidence_threshold = confidence_threshold
        self.top_k = top_k
        self.hypothesis_template = hypothesis_template
        self.multi_label = multi_label
        self.max_input_length = max_input_length

    def classify(self, text: str) -> list[ClassificationRecord]:
        if not text or not text.strip():
            return []

        truncated = text[: self.max_input_length]
        records: list[ClassificationRecord] = []
        model_available = True

        for family in self.taxonomy.all_families():
            labels = self.taxonomy.get_labels(family)
            if not labels:
                continue
            try:
                results = self.client.classify(
                    truncated,
                    candidate_labels=labels,
                    hypothesis_template=self.hypothesis_template,
                    multi_label=self.multi_label,
                )
            except Exception:  # noqa: BLE001
                logger.warning("classification_family_failed", family=family.value)
                model_available = False
                break

            if not results:
                model_available = False
                break

            above = [r for r in results if r.score >= self.confidence_threshold]
            above.sort(key=lambda r: -r.score)
            for rank, result in enumerate(above[: self.top_k], start=1):
                records.append(
                    ClassificationRecord(
                        label=result.label,
                        score=result.score,
                        taxonomy_family=family,
                        classification_model=self.client.model_name,
                        rank=rank,
                    )
                )

        if not model_available or not records:
            logger.info("classification_using_fallback")
            return self.fallback.classify(text)
        return records
