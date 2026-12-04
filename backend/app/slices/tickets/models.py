"""SQLAlchemy schema for tickets slice."""

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import BYTEA, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import SEVERITY_LABEL_ENUM, TICKET_PROVIDER_ENUM, TICKET_STATUS_ENUM


class Ticket(Base):
	__tablename__ = "tickets"
	__table_args__ = (
		sa.UniqueConstraint("article_id", "user_id", "provider"),
		sa.Index("ix_tickets_user", "user_id"),
		sa.Index("ix_tickets_status", "status"),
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
	provider: Mapped[str] = mapped_column(
		TICKET_PROVIDER_ENUM,
		nullable=False,
		server_default=sa.text("'trello'"),
	)
	external_id: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
	external_url: Mapped[str | None] = mapped_column(sa.String(1024), nullable=True)
	title: Mapped[str] = mapped_column(sa.String(512), nullable=False)
	description: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
	severity_label: Mapped[str] = mapped_column(SEVERITY_LABEL_ENUM, nullable=False)
	status: Mapped[str] = mapped_column(
		TICKET_STATUS_ENUM,
		nullable=False,
		server_default=sa.text("'open'"),
	)
	auto_created: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("false"))
	due_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
	synced_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
	created_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)
	updated_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)


class IntegrationConfig(Base):
	__tablename__ = "integration_configs"
	__table_args__ = (
		sa.UniqueConstraint("user_id", "provider"),
		sa.Index("ix_integration_configs_user", "user_id"),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	user_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
	)
	provider: Mapped[str] = mapped_column(
		TICKET_PROVIDER_ENUM,
		nullable=False,
		server_default=sa.text("'trello'"),
	)
	config_encrypted: Mapped[bytes] = mapped_column(BYTEA, nullable=False)
	is_active: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("true"))
	last_verified_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
	created_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)
	updated_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)


class AuditLog(Base):
	__tablename__ = "audit_logs"
	__table_args__ = (
		sa.Index("ix_audit_logs_user", "user_id"),
		sa.Index("ix_audit_logs_created", "created_at"),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	user_id: Mapped[uuid.UUID | None] = mapped_column(
		UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
	)
	action: Mapped[str] = mapped_column(sa.String(100), nullable=False)
	resource_type: Mapped[str] = mapped_column(sa.String(100), nullable=False)
	resource_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
	details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
	request_id: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
	created_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)

