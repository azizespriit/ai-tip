"""Repository for Stage-1 raw artifacts."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.slices.cti.models import CtiRawArtifact


class DuplicateRawArtifactError(RuntimeError):
    def __init__(self, artifact: CtiRawArtifact) -> None:
        super().__init__("raw_artifact_duplicate_source_item")
        self.artifact = artifact


class RawArtifactRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_source_item(self, *, source_id: UUID, source_item_id: str) -> CtiRawArtifact | None:
        stmt = select(CtiRawArtifact).where(
            CtiRawArtifact.source_id == source_id,
            CtiRawArtifact.source_item_id == source_item_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_id(self, artifact_id: UUID) -> CtiRawArtifact | None:
        stmt = select(CtiRawArtifact).where(CtiRawArtifact.id == artifact_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def create_artifact(
        self,
        *,
        source_id: UUID,
        ingestion_job_id: UUID | None,
        article_id: UUID | None,
        source_type: str,
        source_name: str,
        source_item_id: str | None,
        raw_url: str | None,
        canonical_url: str | None,
        title: str | None,
        summary: str | None,
        raw_content: str | None,
        raw_payload: dict | None,
        content_type: str | None,
        http_status: int | None,
        fetch_status: str,
        rejection_reason: str | None,
        error_message: str | None,
        dispatch_to_stage2: bool,
        fetched_at: datetime | None = None,
    ) -> CtiRawArtifact:
        artifact = CtiRawArtifact(
            source_id=source_id,
            ingestion_job_id=ingestion_job_id,
            article_id=article_id,
            source_type=source_type,
            source_name=source_name,
            source_item_id=source_item_id,
            raw_url=raw_url,
            canonical_url=canonical_url,
            title=title,
            summary=summary,
            raw_content=raw_content,
            raw_payload=raw_payload,
            content_type=content_type,
            http_status=http_status,
            fetch_status=fetch_status,
            rejection_reason=rejection_reason,
            error_message=error_message,
            dispatch_to_stage2=dispatch_to_stage2,
            fetched_at=fetched_at or datetime.now(UTC),
        )
        self.db.add(artifact)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            # Race-safe handling for the unique source-item index.
            if source_item_id:
                existing = self.get_by_source_item(source_id=source_id, source_item_id=source_item_id)
                if existing is not None:
                    raise DuplicateRawArtifactError(existing) from exc
            raise
        self.db.refresh(artifact)
        return artifact

    def attach_article(self, artifact: CtiRawArtifact, *, article_id: UUID, dispatch_to_stage2: bool) -> CtiRawArtifact:
        artifact.article_id = article_id
        artifact.dispatch_to_stage2 = dispatch_to_stage2
        self.db.add(artifact)
        self.db.commit()
        self.db.refresh(artifact)
        return artifact

    def mark_dispatched(self, artifact: CtiRawArtifact) -> None:
        artifact.dispatch_to_stage2 = True
        self.db.add(artifact)
        self.db.commit()

    def get_latest_kev_cve_artifact(self, *, cve_id: str) -> CtiRawArtifact | None:
        stmt = (
            select(CtiRawArtifact)
            .where(CtiRawArtifact.source_item_id == f"kev:{cve_id}")
            .order_by(CtiRawArtifact.fetched_at.desc())
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_latest_kev_snapshot_time(self) -> datetime | None:
        stmt = select(func.max(CtiRawArtifact.fetched_at)).where(CtiRawArtifact.source_item_id.like("kev:%"))
        value = self.db.execute(stmt).scalar_one_or_none()
        if isinstance(value, datetime):
            return value
        return None
