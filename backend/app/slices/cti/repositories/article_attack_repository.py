"""Repository for Stage-3 ATT&CK mappings."""

from __future__ import annotations

from typing import TypedDict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.cti.models import CtiArticleAttackTechnique


class AttackTechniqueInput(TypedDict, total=False):
    technique_id: str
    technique_name: str
    matched_keyword: str | None
    mapping_method: str
    evidence_span: str | None
    confidence: float | None
    evidence_snippets: list[str] | None
    supporting_span_count: int | None
    source_model: str | None
    attack_version: str | None


class ArticleAttackRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_article(self, *, article_id: UUID) -> list[CtiArticleAttackTechnique]:
        stmt = select(CtiArticleAttackTechnique).where(CtiArticleAttackTechnique.article_id == article_id)
        return list(self.db.execute(stmt).scalars().all())

    def bulk_upsert(
        self,
        *,
        article_id: UUID,
        records: list[AttackTechniqueInput],
        commit: bool = False,
    ) -> list[CtiArticleAttackTechnique]:
        if not records:
            return []

        existing_stmt = select(CtiArticleAttackTechnique).where(CtiArticleAttackTechnique.article_id == article_id)
        existing_rows = list(self.db.execute(existing_stmt).scalars().all())
        existing_by_technique = {row.technique_id: row for row in existing_rows}

        persisted: list[CtiArticleAttackTechnique] = []
        for record in records:
            technique_id = record["technique_id"]
            current = existing_by_technique.get(technique_id)
            if current is not None:
                incoming_confidence = record["confidence"] or 0.0
                current_confidence = current.confidence or 0.0
                if incoming_confidence >= current_confidence:
                    current.technique_name = record["technique_name"]
                    current.matched_keyword = record["matched_keyword"]
                    current.mapping_method = record["mapping_method"]
                    current.evidence_span = record["evidence_span"]
                    current.confidence = record["confidence"]
                    self.db.add(current)
                persisted.append(current)
                continue

            row = CtiArticleAttackTechnique(
                article_id=article_id,
                technique_id=technique_id,
                technique_name=record["technique_name"],
                matched_keyword=record["matched_keyword"],
                mapping_method=record["mapping_method"],
                evidence_span=record["evidence_span"],
                confidence=record["confidence"],
                evidence_snippets=record.get("evidence_snippets"),
                supporting_span_count=record.get("supporting_span_count"),
                source_model=record.get("source_model"),
                attack_version=record.get("attack_version"),
            )
            self.db.add(row)
            persisted.append(row)
            existing_by_technique[technique_id] = row

        if commit:
            self.db.commit()
        else:
            self.db.flush()
        return persisted
