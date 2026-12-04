"""Dashboard stats and pipeline health handler."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.slices.cti.models.article import CtiArticle
from app.slices.cti.models.ingestion_job import IngestionJob
from app.slices.ioc.models import Ioc
from app.slices.scoring.models import ThreatScore
from app.slices.cti.schemas.dashboard import (
    ArticleStatusBreakdown,
    DashboardStatsResponse,
    PipelineHealthResponse,
)


def get_dashboard_stats(db: Session, *, score_user_id: UUID | None = None) -> DashboardStatsResponse:
    now = datetime.now(UTC)
    yesterday = now - timedelta(hours=24)

    total_articles = db.scalar(select(func.count(CtiArticle.id))) or 0
    total_iocs = db.scalar(select(func.count(Ioc.id))) or 0
    articles_last_24h = db.scalar(
        select(func.count(CtiArticle.id)).where(CtiArticle.created_at >= yesterday)
    ) or 0

    severity_counts: dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    severity_stmt = select(ThreatScore.severity_label, func.count(ThreatScore.id))
    if score_user_id is not None:
        severity_stmt = severity_stmt.where(ThreatScore.user_id == score_user_id)
    rows = db.execute(severity_stmt.group_by(ThreatScore.severity_label)).all()
    for label, cnt in rows:
        if label and label.lower() in severity_counts:
            severity_counts[label.lower()] = cnt

    return DashboardStatsResponse(
        total_articles=total_articles,
        total_iocs=total_iocs,
        total_tickets=0,
        critical_threats=severity_counts["critical"],
        high_threats=severity_counts["high"],
        medium_threats=severity_counts["medium"],
        low_threats=severity_counts["low"],
        articles_last_24h=articles_last_24h,
    )


def get_pipeline_health(db: Session) -> PipelineHealthResponse:
    now = datetime.now(UTC)
    yesterday = now - timedelta(hours=24)

    status_rows = db.execute(
        select(CtiArticle.status, func.count(CtiArticle.id))
        .group_by(CtiArticle.status)
    ).all()
    statuses = {row[0]: row[1] for row in status_rows}

    jobs_pending = db.scalar(
        select(func.count(IngestionJob.id)).where(IngestionJob.status == "pending")
    ) or 0
    jobs_running = db.scalar(
        select(func.count(IngestionJob.id)).where(IngestionJob.status == "running")
    ) or 0
    jobs_completed_24h = db.scalar(
        select(func.count(IngestionJob.id)).where(
            IngestionJob.status == "completed",
            IngestionJob.completed_at >= yesterday,
        )
    ) or 0
    jobs_failed_24h = db.scalar(
        select(func.count(IngestionJob.id)).where(
            IngestionJob.status == "failed",
            IngestionJob.completed_at >= yesterday,
        )
    ) or 0

    last_ingestion_at = db.scalar(select(func.max(IngestionJob.started_at)))

    return PipelineHealthResponse(
        article_statuses=ArticleStatusBreakdown(
            raw=statuses.get("raw", 0),
            cleaned=statuses.get("cleaned", 0),
            enriched=statuses.get("enriched", 0),
            cve_enriched=statuses.get("cve_enriched", 0),
            embedded=statuses.get("embedded", 0),
            failed=statuses.get("failed", 0),
        ),
        jobs_pending=jobs_pending,
        jobs_running=jobs_running,
        jobs_completed_24h=jobs_completed_24h,
        jobs_failed_24h=jobs_failed_24h,
        last_ingestion_at=last_ingestion_at,
    )
