"""Dramatiq actors for deterministic scoring workflows."""

from __future__ import annotations

from contextlib import contextmanager
from uuid import UUID

import dramatiq
import structlog

from app.core.config import settings
from app.core.db.session import SessionLocal
from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401
from app.slices.scoring.repository import ScoringRepository
from app.slices.scoring.service import ScoringService


logger = structlog.get_logger(__name__)


@contextmanager
def _service_context():
    db = SessionLocal()
    try:
        repository = ScoringRepository(db)
        service = ScoringService(repository)
        yield service, repository
    finally:
        db.close()


@dramatiq.actor(
    queue_name=settings.scoring_queue,
    max_retries=0,
    time_limit=1_800_000,
)
def recalculate_all_scores(*, trigger: str = "manual") -> None:
    with _service_context() as (_service, repository):
        user_ids = repository.list_profiled_user_ids()
    for user_id in user_ids:
        recalculate_user_scores.send(user_id=str(user_id), trigger=f"{trigger}:fanout")
    logger.info(
        "scoring_recalc_all_dispatched",
        trigger=trigger,
        users=len(user_ids),
    )


@dramatiq.actor(
    queue_name=settings.scoring_queue,
    max_retries=1,
    min_backoff=30_000,
    max_backoff=300_000,
    time_limit=1_800_000,
)
def recalculate_user_scores(*, user_id: str, trigger: str = "manual") -> None:
    parsed_user_id = UUID(user_id)
    with _service_context() as (service, _repository):
        stats = service.recalculate_user_scores(
            user_id=parsed_user_id,
            batch_size=settings.scoring_recalc_batch_size,
        )
    logger.info(
        "scoring_recalc_user_completed",
        trigger=trigger,
        user_id=user_id,
        processed=stats["processed"],
        success=stats["success"],
        failed=stats["failed"],
    )


@dramatiq.actor(
    queue_name=settings.scoring_queue,
    max_retries=1,
    min_backoff=30_000,
    max_backoff=300_000,
    time_limit=1_800_000,
)
def score_article_for_profiled_users(*, article_id: str, trigger: str = "stage5") -> None:
    parsed_article_id = UUID(article_id)
    with _service_context() as (service, repository):
        user_ids = repository.list_profiled_user_ids()
        success = 0
        failed = 0
        for user_id in user_ids:
            try:
                service.compute_and_persist(article_id=parsed_article_id, user_id=user_id)
                success += 1
            except Exception:  # noqa: BLE001
                failed += 1
                logger.exception(
                    "scoring_article_fanout_failed",
                    article_id=article_id,
                    user_id=str(user_id),
                    trigger=trigger,
                )
    logger.info(
        "scoring_article_fanout_completed",
        article_id=article_id,
        trigger=trigger,
        users=len(user_ids),
        success=success,
        failed=failed,
    )
