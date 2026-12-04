"""SQLAlchemy schema for auth slice."""

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import USER_ROLE_ENUM


class User(Base):
	__tablename__ = "users"

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	email: Mapped[str] = mapped_column(sa.String(255), nullable=False, unique=True)
	hashed_password: Mapped[str] = mapped_column(sa.String(255), nullable=False)
	full_name: Mapped[str] = mapped_column(sa.String(255), nullable=False)
	role: Mapped[str] = mapped_column(USER_ROLE_ENUM, nullable=False, server_default=sa.text("'viewer'"))
	is_active: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("true"))
	last_login_at: Mapped[sa.DateTime | None] = mapped_column(
		sa.DateTime(timezone=True), nullable=True, default=None
	)
	created_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)
	updated_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)


class RefreshToken(Base):
	__tablename__ = "refresh_tokens"
	__table_args__ = (
		sa.Index("ix_refresh_tokens_user_id", "user_id"),
		sa.Index(
			"ix_refresh_tokens_expires_active",
			"expires_at",
			postgresql_where=sa.text("revoked = FALSE"),
		),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	user_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
	)
	token_hash: Mapped[str] = mapped_column(sa.String(255), nullable=False, unique=True)
	expires_at: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
	revoked: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("false"))
	created_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)

