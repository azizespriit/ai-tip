"""Repository for pipeline dead-letter queue."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.cti.models.dead_letter import PipelineDeadLetter


class DeadLetterRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def insert(
        self,
        *,
        article_id: UUID | None,
        stage: str,
        error_type: str,
        error_message: str | None = None,
        payload_json: dict | None = None,
        commit: bool = True,
    ) -> PipelineDeadLetter:
        entry = PipelineDeadLetter(
            article_id=article_id,
            stage=stage,
            error_type=error_type,
            error_message=error_message,
            payload_json=payload_json,
        )
        self.db.add(entry)
        if commit:
            self.db.commit()
            self.db.refresh(entry)
        return entry

    def list_unresolved(self, *, stage: str | None = None, limit: int = 100) -> list[PipelineDeadLetter]:
        stmt = select(PipelineDeadLetter).where(PipelineDeadLetter.resolved.is_(False))
        if stage:
            stmt = stmt.where(PipelineDeadLetter.stage == stage)
        stmt = stmt.order_by(PipelineDeadLetter.created_at.desc()).limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def mark_retried(self, entry: PipelineDeadLetter, *, commit: bool = True) -> None:
        entry.retry_count += 1
        entry.last_retried_at = datetime.now(UTC)
        self.db.add(entry)
        if commit:
            self.db.commit()

    def mark_resolved(self, entry: PipelineDeadLetter, *, commit: bool = True) -> None:
        entry.resolved = True
        self.db.add(entry)
        if commit:
            self.db.commit()
