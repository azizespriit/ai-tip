"""SQLAlchemy schema for enriched CVE records."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import SEVERITY_LABEL_ENUM


class Cve(Base):
    __tablename__ = "cves"
    __table_args__ = (
        sa.UniqueConstraint("cve_id"),
        sa.Index("ix_cves_in_kev", "in_kev", postgresql_where=sa.text("in_kev = TRUE")),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )
    cve_id: Mapped[str] = mapped_column(sa.String(20), nullable=False)
    description: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    cvss_base_score: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
    cvss_severity: Mapped[str | None] = mapped_column(SEVERITY_LABEL_ENUM, nullable=True)
    epss_score: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
    epss_percentile: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
    in_kev: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("false"))
    kev_date_added: Mapped[sa.Date | None] = mapped_column(sa.Date(), nullable=True)
    nvd_last_modified: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    cpe_matches: Mapped[list[dict] | None] = mapped_column(JSONB, nullable=True)
    nvd_provenance: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    epss_provenance: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    kev_provenance: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("NOW()"),
    )
    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("NOW()"),
    )
