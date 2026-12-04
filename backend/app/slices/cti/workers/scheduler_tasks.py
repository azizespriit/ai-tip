"""APScheduler registration for CTI Stage-1 and Stage-4 scheduled dispatch."""

from __future__ import annotations

from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import settings
from app.slices.cti.workers.enrich_tasks import stage4_refresh_epss_all_cves
from app.slices.cti.workers.ingestion_tasks import run_cti_due_sources


def enqueue_due_rss_sources() -> None:
    run_cti_due_sources.send("rss")


def enqueue_due_kev_sources() -> None:
    run_cti_due_sources.send("kev")


def enqueue_due_epss_sources() -> None:
    run_cti_due_sources.send("epss")


def enqueue_stage4_daily_epss_refresh() -> None:
    stage4_refresh_epss_all_cves.send()


def run_pipeline_recovery() -> None:
    """Reap stuck jobs and re-dispatch orphaned articles."""
    from app.core.db.session import SessionLocal
    from app.slices.cti.services.orchestration.recovery_service import (
        reap_stuck_jobs,
        recover_orphaned_articles,
    )

    db = SessionLocal()
    try:
        reap_stuck_jobs(db)
        recover_orphaned_articles(db)
    finally:
        db.close()


def register_cti_scheduler_jobs(scheduler) -> None:
    scheduler.add_job(
        enqueue_due_rss_sources,
        IntervalTrigger(minutes=settings.cti_schedule_rss_minutes),
        id="cti_rss_due_dispatch",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.add_job(
        enqueue_due_kev_sources,
        IntervalTrigger(minutes=settings.cti_schedule_kev_minutes),
        id="cti_kev_due_dispatch",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.add_job(
        enqueue_due_epss_sources,
        CronTrigger(hour=settings.cti_schedule_epss_hour_utc, minute=0),
        id="cti_epss_due_dispatch",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.add_job(
        run_pipeline_recovery,
        IntervalTrigger(minutes=5),
        id="cti_pipeline_recovery",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.add_job(
        enqueue_stage4_daily_epss_refresh,
        CronTrigger(hour=settings.cti_schedule_epss_hour_utc, minute=0),
        id="cti_stage4_epss_refresh",
        replace_existing=True,
        max_instances=1,
    )
