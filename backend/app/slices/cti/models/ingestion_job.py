"""SQLAlchemy schema for CTI ingestion jobs."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import INGESTION_JOB_STATUS_ENUM, INGESTION_JOB_TYPE_ENUM


class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"
    __table_args__ = (
        sa.CheckConstraint("articles_fetched >= 0", name="fetched_non_negative"),
        sa.CheckConstraint("articles_processed >= 0", name="processed_non_negative"),
        sa.CheckConstraint("articles_failed >= 0", name="failed_non_negative"),
        sa.Index("ix_ingestion_jobs_source", "source_id"),
        sa.Index("ix_ingestion_jobs_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("cti_sources.id", ondelete="CASCADE"), nullable=True
    )
    job_type: Mapped[str] = mapped_column(INGESTION_JOB_TYPE_ENUM, nullable=False)
    status: Mapped[str] = mapped_column(
        INGESTION_JOB_STATUS_ENUM,
        nullable=False,
        server_default=sa.text("'pending'"),
    )
    articles_fetched: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default=sa.text("0"))
    articles_processed: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default=sa.text("0"))
    articles_failed: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default=sa.text("0"))
    error_message: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    started_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    completed_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    heartbeat_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    retry_count: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default=sa.text("0"))
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
