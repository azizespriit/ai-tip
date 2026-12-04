"""Repository for article IOC persistence used by Stage-3."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TypedDict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.ioc.models import Ioc


class IocRecordInput(TypedDict):
    ioc_type: str
    value: str
    context: str | None
    extraction_method: str
    confidence: float | None
    is_whitelisted: bool


class IocRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_article(self, *, article_id: UUID) -> list[Ioc]:
        stmt = select(Ioc).where(Ioc.article_id == article_id).order_by(Ioc.ioc_type.asc(), Ioc.value.asc())
        return list(self.db.execute(stmt).scalars().all())

    def bulk_upsert(
        self,
        *,
        article_id: UUID,
        records: list[IocRecordInput],
        commit: bool = False,
    ) -> list[Ioc]:
        if not records:
            return []

        existing_stmt = select(Ioc).where(Ioc.article_id == article_id)
        existing_rows = list(self.db.execute(existing_stmt).scalars().all())
        existing_by_key = {(row.ioc_type, row.value): row for row in existing_rows}

        persisted: list[Ioc] = []
        now = datetime.now(UTC)
        for record in records:
            key = (record["ioc_type"], record["value"])
            current = existing_by_key.get(key)
            if current is not None:
                current.last_seen_at = now
                current.context = record["context"] or current.context
                current.confidence = record["confidence"] if record["confidence"] is not None else current.confidence
                current.extraction_method = record["extraction_method"] or current.extraction_method
                current.is_whitelisted = record["is_whitelisted"]
                self.db.add(current)
                persisted.append(current)
                continue

            row = Ioc(
                article_id=article_id,
                ioc_type=record["ioc_type"],
                value=record["value"],
                context=record["context"],
                extraction_method=record["extraction_method"],
                confidence=record["confidence"],
                is_whitelisted=record["is_whitelisted"],
                first_seen_at=now,
                last_seen_at=now,
            )
            self.db.add(row)
            persisted.append(row)
            existing_by_key[key] = row

        if commit:
            self.db.commit()
        else:
            self.db.flush()
        return persisted
