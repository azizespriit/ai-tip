"""Repository for Stage-4 article-to-CVE linking."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.slices.cti.models import ArticleCve


class ArticleCveRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_link(self, *, article_id: UUID, cve_id: UUID) -> ArticleCve | None:
        stmt = select(ArticleCve).where(
            and_(
                ArticleCve.article_id == article_id,
                ArticleCve.cve_id == cve_id,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def ensure_link(self, *, article_id: UUID, cve_id: UUID, commit: bool = False) -> ArticleCve:
        existing = self.get_link(article_id=article_id, cve_id=cve_id)
        if existing is not None:
            return existing
        row = ArticleCve(article_id=article_id, cve_id=cve_id)
        self.db.add(row)
        if commit:
            self.db.commit()
            self.db.refresh(row)
        else:
            self.db.flush()
        return row

    def list_for_article(self, *, article_id: UUID) -> list[ArticleCve]:
        stmt = select(ArticleCve).where(ArticleCve.article_id == article_id)
        return list(self.db.execute(stmt).scalars().all())
