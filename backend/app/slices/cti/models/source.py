"""SQLAlchemy schema for CTI sources."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import SOURCE_TYPE_ENUM, TRUST_LEVEL_ENUM


class CtiSource(Base):
    __tablename__ = "cti_sources"
    __table_args__ = (
        sa.CheckConstraint("fetch_interval > 0", name="fetch_interval_positive"),
        sa.CheckConstraint(
            "api_subtype IS NULL OR api_subtype IN ('kev','epss')",
            name="api_subtype_allowed_values",
        ),
        sa.CheckConstraint(
            "((source_type = 'api' AND api_subtype IS NOT NULL) OR (source_type <> 'api' AND api_subtype IS NULL))",
            name="api_subtype_matches_source_type",
        ),
        sa.Index("ix_cti_sources_active", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(sa.String(255), nullable=False, unique=True)
    source_type: Mapped[str] = mapped_column(SOURCE_TYPE_ENUM, nullable=False)
    api_subtype: Mapped[str | None] = mapped_column(sa.String(32), nullable=True)
    url: Mapped[str] = mapped_column(sa.String(1024), nullable=False)
    trust_level: Mapped[str] = mapped_column(
        TRUST_LEVEL_ENUM,
        nullable=False,
        server_default=sa.text("'medium'"),
    )
    fetch_interval: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default=sa.text("3600"))
    is_active: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("true"))
    is_cti_source: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("true"))
    last_fetched_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
    )
