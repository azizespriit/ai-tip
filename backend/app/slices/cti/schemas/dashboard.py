"""Dashboard stats and pipeline health schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class DashboardStatsResponse(BaseModel):
    total_articles: int
    total_iocs: int
    total_tickets: int
    critical_threats: int
    high_threats: int
    medium_threats: int
    low_threats: int
    articles_last_24h: int


class ArticleStatusBreakdown(BaseModel):
    raw: int = 0
    cleaned: int = 0
    enriched: int = 0
    cve_enriched: int = 0
    embedded: int = 0
    failed: int = 0


class PipelineHealthResponse(BaseModel):
    article_statuses: ArticleStatusBreakdown
    jobs_pending: int
    jobs_running: int
    jobs_completed_24h: int
    jobs_failed_24h: int
    last_ingestion_at: datetime | None
