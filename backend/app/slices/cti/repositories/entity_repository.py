"""Repository for threat entity persistence used by Stage-3."""

from __future__ import annotations

from typing import TypedDict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.cti.models import ThreatEntity


class ThreatEntityInput(TypedDict, total=False):
    entity_type: str
    value: str
    confidence: float
    extraction_model: str
    normalized_value: str | None
    status: str | None
    evidence_text: str | None
    span_start: int | None
    span_end: int | None


class EntityRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_article(self, *, article_id: UUID) -> list[ThreatEntity]:
        stmt = select(ThreatEntity).where(ThreatEntity.article_id == article_id)
        return list(self.db.execute(stmt).scalars().all())

    def bulk_upsert(
        self,
        *,
        article_id: UUID,
        records: list[ThreatEntityInput],
        commit: bool = False,
    ) -> list[ThreatEntity]:
        if not records:
            return []

        existing_stmt = select(ThreatEntity).where(ThreatEntity.article_id == article_id)
        existing_rows = list(self.db.execute(existing_stmt).scalars().all())
        existing_by_key = {(row.entity_type, row.value): row for row in existing_rows}

        persisted: list[ThreatEntity] = []
        for record in records:
            key = (record["entity_type"], record["value"])
            current = existing_by_key.get(key)
            if current is not None:
                if record["confidence"] > current.confidence:
                    current.confidence = record["confidence"]
                    current.extraction_model = record["extraction_model"]
                    self.db.add(current)
                persisted.append(current)
                continue

            row = ThreatEntity(
                article_id=article_id,
                entity_type=record["entity_type"],
                value=record["value"],
                confidence=record["confidence"],
                extraction_model=record["extraction_model"],
                normalized_value=record.get("normalized_value"),
                status=record.get("status"),
                evidence_text=record.get("evidence_text"),
                span_start=record.get("span_start"),
                span_end=record.get("span_end"),
            )
            self.db.add(row)
            persisted.append(row)
            existing_by_key[key] = row

        if commit:
            self.db.commit()
        else:
            self.db.flush()
        return persisted
