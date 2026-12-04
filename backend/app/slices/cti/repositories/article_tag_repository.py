"""Repository for Stage-3 article tags."""

from __future__ import annotations

from typing import TypedDict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.cti.models import CtiArticleTag


class ArticleTagInput(TypedDict, total=False):
    label: str
    score: float
    classification_model: str
    taxonomy_family: str | None
    rank: int | None


class ArticleTagRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_article(self, *, article_id: UUID) -> list[CtiArticleTag]:
        stmt = select(CtiArticleTag).where(CtiArticleTag.article_id == article_id)
        return list(self.db.execute(stmt).scalars().all())

    def bulk_upsert(
        self,
        *,
        article_id: UUID,
        records: list[ArticleTagInput],
        commit: bool = False,
    ) -> list[CtiArticleTag]:
        if not records:
            return []

        existing_stmt = select(CtiArticleTag).where(CtiArticleTag.article_id == article_id)
        existing_rows = list(self.db.execute(existing_stmt).scalars().all())
        existing_by_label = {row.label: row for row in existing_rows}

        persisted: list[CtiArticleTag] = []
        for record in records:
            label = record["label"]
            current = existing_by_label.get(label)
            if current is not None:
                if record["score"] > current.score:
                    current.score = record["score"]
                    current.classification_model = record["classification_model"]
                    self.db.add(current)
                persisted.append(current)
                continue

            row = CtiArticleTag(
                article_id=article_id,
                label=label,
                score=record["score"],
                classification_model=record["classification_model"],
                taxonomy_family=record.get("taxonomy_family"),
                rank=record.get("rank"),
            )
            self.db.add(row)
            persisted.append(row)
            existing_by_label[label] = row

        if commit:
            self.db.commit()
        else:
            self.db.flush()
        return persisted
