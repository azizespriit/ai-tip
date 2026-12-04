"""SQLAlchemy schema for scoring slice."""

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import SEVERITY_LABEL_ENUM


class ThreatScore(Base):
	__tablename__ = "threat_scores"
	__table_args__ = (
		sa.CheckConstraint(
			"relevance_score >= 0 AND relevance_score <= 100",
			name="relevance_range",
		),
		sa.CheckConstraint("risk_score >= 0 AND risk_score <= 100", name="risk_range"),
		sa.UniqueConstraint("article_id", "user_id"),
		sa.Index("ix_threat_scores_article_user", "article_id", "user_id"),
		sa.Index("ix_threat_scores_severity", "severity_label"),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	article_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), sa.ForeignKey("cti_articles.id", ondelete="CASCADE"), nullable=False
	)
	user_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
	)
	relevance_score: Mapped[float] = mapped_column(sa.Float(), nullable=False)
	risk_score: Mapped[float] = mapped_column(sa.Float(), nullable=False)
	severity_label: Mapped[str] = mapped_column(SEVERITY_LABEL_ENUM, nullable=False)
	score_explanation: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
	score_breakdown: Mapped[dict] = mapped_column(JSONB, nullable=False)
	computed_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)


class ArchitectureMatch(Base):
	__tablename__ = "architecture_matches"
	__table_args__ = (
		sa.CheckConstraint(
			"match_type IN ('product','vendor','technology','cpe','service')",
			name="match_type_allowed",
		),
		sa.Index("ix_architecture_matches_score", "score_id"),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	score_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), sa.ForeignKey("threat_scores.id", ondelete="CASCADE"), nullable=False
	)
	asset_id: Mapped[uuid.UUID | None] = mapped_column(
		UUID(as_uuid=True),
		sa.ForeignKey("architecture_assets.id", ondelete="SET NULL"),
		nullable=True,
	)
	zone_name: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
	asset_name: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
	match_type: Mapped[str] = mapped_column(sa.String(30), nullable=False)
	confidence: Mapped[float] = mapped_column(sa.Float(), nullable=False)
	matched_text: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)

