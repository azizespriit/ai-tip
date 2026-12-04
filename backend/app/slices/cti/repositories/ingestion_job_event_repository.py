"""Repository for ingestion job event trail."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.cti.models.ingestion_job_event import IngestionJobEvent


class IngestionJobEventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_event(
        self,
        *,
        job_id: UUID,
        event_kind: str,
        stage: str,
        article_id: UUID | None = None,
        artifact_id: UUID | None = None,
        decision: str | None = None,
        reason: str | None = None,
        metadata: dict | None = None,
    ) -> IngestionJobEvent:
        event = IngestionJobEvent(
            job_id=job_id,
            article_id=article_id,
            artifact_id=artifact_id,
            event_kind=event_kind,
            stage=stage,
            decision=decision,
            reason=reason,
            metadata_json=metadata,
        )
        self.db.add(event)
        self.db.flush()
        return event

    def list_events_by_job(self, job_id: UUID, *, limit: int = 500) -> list[IngestionJobEvent]:
        stmt = (
            select(IngestionJobEvent)
            .where(IngestionJobEvent.job_id == job_id)
            .order_by(IngestionJobEvent.created_at)
            .limit(limit)
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_events_by_article(self, article_id: UUID, *, limit: int = 100) -> list[IngestionJobEvent]:
        stmt = (
            select(IngestionJobEvent)
            .where(IngestionJobEvent.article_id == article_id)
            .order_by(IngestionJobEvent.created_at)
            .limit(limit)
        )
        return list(self.db.execute(stmt).scalars().all())
