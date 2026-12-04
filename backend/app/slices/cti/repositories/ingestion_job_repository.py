"""Repository for CTI ingestion jobs."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.cti.models import IngestionJob


class IngestionJobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _create_job(self, *, source_id: UUID | None, job_type: str) -> IngestionJob:
        job = IngestionJob(
            source_id=source_id,
            job_type=job_type,
            status="running",
            started_at=datetime.now(UTC),
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def create_fetch_job(self, *, source_id: UUID | None) -> IngestionJob:
        return self._create_job(source_id=source_id, job_type="fetch")

    def create_clean_job(self, *, source_id: UUID | None) -> IngestionJob:
        return self._create_job(source_id=source_id, job_type="clean")

    def create_extract_job(self, *, source_id: UUID | None) -> IngestionJob:
        return self._create_job(source_id=source_id, job_type="extract")

    def create_enrich_job(self, *, source_id: UUID | None) -> IngestionJob:
        return self._create_job(source_id=source_id, job_type="enrich")

    def create_embed_job(self, *, source_id: UUID | None) -> IngestionJob:
        return self._create_job(source_id=source_id, job_type="embed")

    def get_job_by_id(self, job_id: UUID) -> IngestionJob | None:
        stmt = select(IngestionJob).where(IngestionJob.id == job_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_jobs(self, *, limit: int = 50, source_id: UUID | None = None) -> list[IngestionJob]:
        stmt = select(IngestionJob)
        if source_id is not None:
            stmt = stmt.where(IngestionJob.source_id == source_id)
        stmt = stmt.order_by(IngestionJob.created_at.desc()).limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def increment_fetched(self, job: IngestionJob, *, by: int = 1) -> None:
        job.articles_fetched += by
        self.db.add(job)
        self.db.commit()

    def increment_processed(self, job: IngestionJob, *, by: int = 1) -> None:
        job.articles_processed += by
        self.db.add(job)
        self.db.commit()

    def increment_failed(self, job: IngestionJob, *, by: int = 1) -> None:
        job.articles_failed += by
        self.db.add(job)
        self.db.commit()

    def complete_job(self, job: IngestionJob) -> IngestionJob:
        job.status = "completed"
        job.completed_at = datetime.now(UTC)
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def fail_job(self, job: IngestionJob, *, error_message: str | None = None) -> IngestionJob:
        job.status = "failed"
        job.error_message = error_message
        job.completed_at = datetime.now(UTC)
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job
