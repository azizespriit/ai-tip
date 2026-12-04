"""SQLAlchemy schema for architecture slice."""

import uuid

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.core.db.enums import ARCHITECTURE_STATUS_ENUM, ASSET_CRITICALITY_ENUM, ZONE_TYPE_ENUM


class ArchitectureDocument(Base):
	__tablename__ = "architecture_documents"
	__table_args__ = (
		sa.CheckConstraint("file_size_bytes > 0", name="file_size_positive"),
		sa.Index("ix_arch_documents_user_id", "user_id"),
		sa.Index("ix_arch_documents_status", "status"),
		sa.UniqueConstraint("user_id"),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	user_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
	)
	original_filename: Mapped[str] = mapped_column(sa.String(255), nullable=False)
	file_path: Mapped[str] = mapped_column(sa.String(512), nullable=False)
	file_hash: Mapped[str] = mapped_column(sa.String(64), nullable=False)
	file_size_bytes: Mapped[int] = mapped_column(sa.Integer(), nullable=False)
	mime_type: Mapped[str] = mapped_column(sa.String(100), nullable=False)
	raw_text: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
	status: Mapped[str] = mapped_column(
		ARCHITECTURE_STATUS_ENUM,
		nullable=False,
		server_default=sa.text("'uploaded'"),
	)
	current_stage: Mapped[str] = mapped_column(sa.String(64), nullable=False, server_default=sa.text("'upload'"))
	progress_percent: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default=sa.text("5"))
	chunks_embedded: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("false"))
	warnings_count: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default=sa.text("0"))
	warning_summary: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
	document_class: Mapped[str | None] = mapped_column(sa.String(32), nullable=True)
	document_class_confidence: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
	error_message: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
	profile_confidence: Mapped[float | None] = mapped_column(sa.Float(), nullable=True)
	created_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)
	updated_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()"), onupdate=sa.text("NOW()")
	)


class ArchitectureProfile(Base):
	__tablename__ = "architecture_profiles"
	__table_args__ = (
		sa.CheckConstraint("version >= 1", name="version_positive"),
		sa.Index("ix_arch_profiles_user_id", "user_id"),
		sa.UniqueConstraint("user_id"),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	document_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True),
		sa.ForeignKey("architecture_documents.id", ondelete="CASCADE"),
		nullable=False,
	)
	user_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
	)
	profile_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
	version: Mapped[int] = mapped_column(sa.Integer(), nullable=False, server_default=sa.text("1"))
	created_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)


class ArchitectureZone(Base):
	__tablename__ = "architecture_zones"
	__table_args__ = (sa.Index("ix_arch_zones_profile_id", "profile_id"),)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	profile_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True),
		sa.ForeignKey("architecture_profiles.id", ondelete="CASCADE"),
		nullable=False,
	)
	zone_name: Mapped[str] = mapped_column(sa.String(255), nullable=False)
	zone_type: Mapped[str] = mapped_column(ZONE_TYPE_ENUM, nullable=False)
	description: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)


class ArchitectureAsset(Base):
	__tablename__ = "architecture_assets"
	__table_args__ = (
		sa.Index("ix_arch_assets_zone_id", "zone_id"),
		sa.Index("ix_arch_assets_criticality", "criticality"),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	zone_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), sa.ForeignKey("architecture_zones.id", ondelete="CASCADE"), nullable=False
	)
	asset_name: Mapped[str] = mapped_column(sa.String(255), nullable=False)
	asset_type: Mapped[str] = mapped_column(sa.String(50), nullable=False)
	vendor: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
	product: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
	version: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
	cpe: Mapped[str | None] = mapped_column(sa.String(512), nullable=True)
	criticality: Mapped[str] = mapped_column(
		ASSET_CRITICALITY_ENUM,
		nullable=False,
		server_default=sa.text("'medium'"),
	)
	exposed_services: Mapped[list[str] | None] = mapped_column(ARRAY(sa.Text()), nullable=True)


class ArchitectureService(Base):
	__tablename__ = "architecture_services"
	__table_args__ = (
		sa.CheckConstraint(
			"port IS NULL OR (port >= 1 AND port <= 65535)",
			name="port_range",
		),
		sa.UniqueConstraint("asset_id", "service_name", "protocol", "port"),
		sa.Index("ix_arch_services_asset_id", "asset_id"),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	asset_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True),
		sa.ForeignKey("architecture_assets.id", ondelete="CASCADE"),
		nullable=False,
	)
	service_name: Mapped[str] = mapped_column(sa.String(255), nullable=False)
	protocol: Mapped[str | None] = mapped_column(sa.String(20), nullable=True)
	port: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
	is_exposed: Mapped[bool] = mapped_column(sa.Boolean(), nullable=False, server_default=sa.text("false"))
	created_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)


class ArchitectureChunk(Base):
	__tablename__ = "architecture_chunks"
	__table_args__ = (
		sa.CheckConstraint("chunk_index >= 0", name="chunk_index_non_negative"),
		sa.CheckConstraint("token_count > 0", name="token_count_positive"),
		sa.UniqueConstraint("document_id", "chunk_index"),
		sa.Index("ix_arch_chunks_document_id", "document_id"),
	)

	id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
	)
	document_id: Mapped[uuid.UUID] = mapped_column(
		UUID(as_uuid=True),
		sa.ForeignKey("architecture_documents.id", ondelete="CASCADE"),
		nullable=False,
	)
	chunk_index: Mapped[int] = mapped_column(sa.Integer(), nullable=False)
	chunk_text: Mapped[str] = mapped_column(sa.Text(), nullable=False)
	token_count: Mapped[int] = mapped_column(sa.Integer(), nullable=False)
	section_title: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
	page_number: Mapped[int | None] = mapped_column(sa.Integer(), nullable=True)
	qdrant_point_id: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
	created_at: Mapped[sa.DateTime] = mapped_column(
		sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")
	)

