"""Stage-3 persistence — single-transaction write for all extraction outputs."""

from __future__ import annotations

from uuid import UUID

import structlog
from sqlalchemy.orm import Session

from app.slices.cti.dto.extract_dto import (
    AttackMappingRecord,
    ClassificationRecord,
    EntityRecord,
    IocRecord,
    Stage3ExtractResult,
)
from app.slices.cti.repositories import (
    ArticleAttackRepository,
    ArticleRepository,
    ArticleTagRepository,
    EntityRepository,
    IocRepository,
)

logger = structlog.get_logger(__name__)


class Stage3PersistenceService:
    """Persist the full Stage-3 result in one transaction.

    All four entity types (IOCs, entities, tags, ATT&CK techniques)
    plus the article status update happen inside a single
    ``commit`` / ``rollback``.
    """

    def __init__(
        self,
        *,
        db: Session,
        article_repository: ArticleRepository,
        ioc_repository: IocRepository,
        entity_repository: EntityRepository,
        article_tag_repository: ArticleTagRepository,
        article_attack_repository: ArticleAttackRepository,
    ) -> None:
        self._db = db
        self._articles = article_repository
        self._iocs = ioc_repository
        self._entities = entity_repository
        self._tags = article_tag_repository
        self._attacks = article_attack_repository

    def persist(
        self,
        result: Stage3ExtractResult,
        *,
        mark_extracted: bool = True,
    ) -> dict:
        """Write all entities to DB and return count summary.

        Raises on DB error after rolling back the transaction.
        """
        article = self._articles.get_article_by_id(result.article_id)
        if article is None:
            raise ValueError(f"stage3:persist:article_not_found:{result.article_id}")

        try:
            persisted_iocs = self._iocs.bulk_upsert(
                article_id=result.article_id,
                records=self._ioc_records_to_dicts(result.iocs),
                commit=False,
            )
            persisted_entities = self._entities.bulk_upsert(
                article_id=result.article_id,
                records=self._entity_records_to_dicts(result.entities),
                commit=False,
            )
            persisted_tags = self._tags.bulk_upsert(
                article_id=result.article_id,
                records=self._classification_records_to_dicts(result.classifications),
                commit=False,
            )
            persisted_attacks = self._attacks.bulk_upsert(
                article_id=result.article_id,
                records=self._attack_records_to_dicts(result.attack_mappings),
                commit=False,
            )

            if mark_extracted:
                self._articles.mark_extracted(article, commit=False)

            self._db.commit()
        except Exception:
            self._db.rollback()
            raise

        counts = {
            "ioc_count": len(persisted_iocs),
            "entity_count": len(persisted_entities),
            "tag_count": len(persisted_tags),
            "attack_count": len(persisted_attacks),
        }
        logger.info("stage3_persisted", article_id=str(result.article_id), **counts)
        return counts

    # ------------------------------------------------------------------
    # DTO → repository dict mappers
    # ------------------------------------------------------------------

    @staticmethod
    def _ioc_records_to_dicts(records: list[IocRecord]) -> list[dict]:
        return [
            {
                "ioc_type": r.ioc_type.value,
                "value": r.normalized_value,
                "context": r.context,
                "extraction_method": r.extraction_method,
                "confidence": r.confidence,
                "is_whitelisted": r.is_whitelisted,
            }
            for r in records
        ]

    @staticmethod
    def _entity_records_to_dicts(records: list[EntityRecord]) -> list[dict]:
        return [
            {
                "entity_type": r.entity_type.value,
                "value": r.normalized_value,
                "normalized_value": r.normalized_value,
                "confidence": r.confidence,
                "extraction_model": r.extraction_model,
                "status": r.status.value if r.status else None,
                "evidence_text": r.evidence_text,
                "span_start": r.span_start,
                "span_end": r.span_end,
            }
            for r in records
        ]

    @staticmethod
    def _classification_records_to_dicts(records: list[ClassificationRecord]) -> list[dict]:
        return [
            {
                "label": r.label,
                "score": r.score,
                "classification_model": r.classification_model,
                "taxonomy_family": r.taxonomy_family.value if r.taxonomy_family else None,
                "rank": r.rank,
            }
            for r in records
        ]

    @staticmethod
    def _attack_records_to_dicts(records: list[AttackMappingRecord]) -> list[dict]:
        return [
            {
                "technique_id": r.technique_id,
                "technique_name": r.technique_name,
                "matched_keyword": r.matched_keyword,
                "mapping_method": r.mapping_method.value,
                "evidence_span": r.evidence_snippets[0] if r.evidence_snippets else None,
                "confidence": r.confidence,
                "evidence_snippets": r.evidence_snippets,
                "supporting_span_count": r.supporting_span_count,
                "source_model": r.source_model,
                "attack_version": r.attack_version,
            }
            for r in records
        ]
