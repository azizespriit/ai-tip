"""SQLAlchemy schema for article <-> CVE correlations."""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class ArticleCve(Base):
    __tablename__ = "article_cves"
    __table_args__ = (
        sa.UniqueConstraint("article_id", "cve_id"),
        sa.Index("ix_article_cves_article", "article_id"),
        sa.Index("ix_article_cves_cve", "cve_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )
    article_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("cti_articles.id", ondelete="CASCADE"),
        nullable=False,
    )
    cve_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("cves.id", ondelete="CASCADE"),
        nullable=False,
    )
