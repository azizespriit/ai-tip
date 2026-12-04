"""Article query handlers."""

from __future__ import annotations

from uuid import UUID

from app.core.common.exceptions import NotFoundError
from app.slices.cti.schemas.article import (
    ArticleDetailResponse,
    ArticleListItemResponse,
    ArticleListResponse,
    ArticleSummaryResponse,
)
from app.slices.cti.services.query import ArticleDetailService, ArticleQueryService


def list_articles(
    service: ArticleQueryService,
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
) -> ArticleListResponse:
    result = service.list_articles(
        page=page,
        page_size=page_size,
        source_id=source_id,
        status=status,
        category=category,
        search=search,
        date_from=date_from,
        date_to=date_to,
        severity_label=severity_label,
        trust_level=trust_level,
        score_user_id=score_user_id,
    )
    return ArticleListResponse(
        items=[ArticleListItemResponse.model_validate(item) for item in result["items"]],
        total=result["total"],
        page=result["page"],
        page_size=result["page_size"],
        pages=result["pages"],
    )


def get_article_detail(service: ArticleDetailService, *, article_id: UUID) -> ArticleDetailResponse:
    payload = service.get_article_detail(article_id=article_id)
    if payload is None:
        raise NotFoundError(detail="CTI article not found", error_code="CTI_ARTICLE_NOT_FOUND")
    return ArticleDetailResponse.model_validate(payload)


def get_article_summary(service: ArticleDetailService, *, article_id: UUID) -> ArticleSummaryResponse:
    payload = service.get_article_summary(article_id=article_id)
    if payload is None:
        raise NotFoundError(
            detail="Article summary is not available for this article",
            error_code="CTI_ARTICLE_SUMMARY_NOT_AVAILABLE",
        )
    return ArticleSummaryResponse.model_validate(payload)
