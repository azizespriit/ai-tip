"""Service for CTI article queries used by dashboard threat views."""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from math import ceil
from typing import Any
from uuid import UUID

from sqlalchemy import exists, func, or_, select

from app.slices.cti.models import ArticleCve, CtiArticle, CtiArticleAttackTechnique, CtiArticleTag, CtiSource, ThreatEntity
from app.slices.ioc.models import Ioc
from app.slices.scoring.models import ThreatScore


def _parse_datetime(value: str | None, *, is_end_of_day: bool = False) -> datetime | None:
    if not value:
        return None
    raw = value.strip()
    if not raw:
        return None
    try:
        if "T" in raw:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            return dt.astimezone(UTC) if dt.tzinfo else dt.replace(tzinfo=UTC)
        parsed_date = date.fromisoformat(raw)
        parsed_time = time.max if is_end_of_day else time.min
        return datetime.combine(parsed_date, parsed_time, tzinfo=UTC)
    except ValueError:
        return None


class ArticleQueryService:
    def __init__(self, db) -> None:
        self.db = db

    def list_articles(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        source_id: UUID | None = None,
        status: str | None = None,
        category: str | None = None,
        search: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        severity_label: str | None = None,
        trust_level: str | None = None,
        score_user_id: UUID | None = None,
    ) -> dict[str, Any]:
        latest_risk_query = select(ThreatScore.risk_score).where(ThreatScore.article_id == CtiArticle.id)
        latest_severity_query = select(ThreatScore.severity_label).where(ThreatScore.article_id == CtiArticle.id)
        latest_score_time_query = select(ThreatScore.computed_at).where(ThreatScore.article_id == CtiArticle.id)
        if score_user_id is not None:
            latest_risk_query = latest_risk_query.where(ThreatScore.user_id == score_user_id)
            latest_severity_query = latest_severity_query.where(ThreatScore.user_id == score_user_id)
            latest_score_time_query = latest_score_time_query.where(ThreatScore.user_id == score_user_id)

        latest_risk = latest_risk_query.order_by(ThreatScore.computed_at.desc()).limit(1).scalar_subquery()
        latest_severity = latest_severity_query.order_by(ThreatScore.computed_at.desc()).limit(1).scalar_subquery()
        latest_score_time = latest_score_time_query.order_by(ThreatScore.computed_at.desc()).limit(1).scalar_subquery()
        ioc_count = (
            select(func.count(Ioc.id))
            .where(Ioc.article_id == CtiArticle.id)
            .scalar_subquery()
        )
        entity_count = (
            select(func.count(ThreatEntity.id))
            .where(ThreatEntity.article_id == CtiArticle.id)
            .scalar_subquery()
        )
        cve_count = (
            select(func.count(ArticleCve.id))
            .where(ArticleCve.article_id == CtiArticle.id)
            .scalar_subquery()
        )
        tag_count = (
            select(func.count(CtiArticleTag.id))
            .where(CtiArticleTag.article_id == CtiArticle.id)
            .scalar_subquery()
        )
        technique_count = (
            select(func.count(CtiArticleAttackTechnique.id))
            .where(CtiArticleAttackTechnique.article_id == CtiArticle.id)
            .scalar_subquery()
        )

        stmt = (
            select(
                CtiArticle.id,
                CtiArticle.source_id,
                CtiSource.name.label("source_name"),
                CtiSource.source_type.label("source_type"),
                CtiSource.trust_level.label("source_trust_level"),
                CtiArticle.title,
                CtiArticle.url,
                CtiArticle.published_at,
                CtiArticle.status,
                latest_severity.label("severity_label"),
                latest_risk.label("risk_score"),
                latest_score_time.label("score_computed_at"),
                ioc_count.label("ioc_count"),
                entity_count.label("threat_entity_count"),
                cve_count.label("cve_count"),
                tag_count.label("tag_count"),
                technique_count.label("technique_count"),
                CtiArticle.language,
                CtiArticle.word_count,
                CtiArticle.rejection_reason,
                CtiArticle.created_at,
                CtiArticle.updated_at,
            )
            .join(CtiSource, CtiSource.id == CtiArticle.source_id)
        )

        if source_id is not None:
            stmt = stmt.where(CtiArticle.source_id == source_id)
        if status:
            stmt = stmt.where(CtiArticle.status == status)
        if trust_level:
            stmt = stmt.where(CtiSource.trust_level == trust_level)
        if severity_label:
            stmt = stmt.where(latest_severity == severity_label)
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    CtiArticle.title.ilike(pattern),
                    CtiArticle.url.ilike(pattern),
                    CtiSource.name.ilike(pattern),
                )
            )
        if category:
            pattern = f"%{category.strip()}%"
            stmt = stmt.where(
                exists(
                    select(CtiArticleTag.id).where(
                        CtiArticleTag.article_id == CtiArticle.id,
                        CtiArticleTag.label.ilike(pattern),
                    )
                )
            )
        parsed_date_from = _parse_datetime(date_from)
        if parsed_date_from is not None:
            stmt = stmt.where(CtiArticle.published_at >= parsed_date_from)
        parsed_date_to = _parse_datetime(date_to, is_end_of_day=True)
        if parsed_date_to is not None:
            stmt = stmt.where(CtiArticle.published_at <= parsed_date_to)

        total = self.db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
        rows = (
            self.db.execute(
                stmt.order_by(CtiArticle.fetched_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .mappings()
            .all()
        )
        items = [dict(row) for row in rows]
        pages = ceil(total / page_size) if total > 0 else 1
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages,
        }
