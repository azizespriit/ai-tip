"""Repository layer for architecture slice."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.slices.architecture.models import (
    ArchitectureAsset,
    ArchitectureChunk,
    ArchitectureDocument,
    ArchitectureProfile,
    ArchitectureService,
    ArchitectureZone,
)


class ArchitectureDocumentMissingError(RuntimeError):
    """Raised when a document row disappears during state transitions."""


class ArchitectureRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_document_by_id(self, document_id: UUID) -> ArchitectureDocument | None:
        stmt = select(ArchitectureDocument).where(ArchitectureDocument.id == document_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_document_by_id_for_user(self, *, document_id: UUID, user_id: UUID) -> ArchitectureDocument | None:
        stmt = select(ArchitectureDocument).where(
            ArchitectureDocument.id == document_id,
            ArchitectureDocument.user_id == user_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_document_by_user_id(self, user_id: UUID) -> ArchitectureDocument | None:
        stmt = select(ArchitectureDocument).where(ArchitectureDocument.user_id == user_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def create_or_replace_document(
        self,
        *,
        user_id: UUID,
        original_filename: str,
        file_path: str,
        file_hash: str,
        file_size_bytes: int,
        mime_type: str,
        status: str,
        stage: str,
        progress_percent: int,
    ) -> ArchitectureDocument:
        existing = self.get_document_by_user_id(user_id)
        if existing is not None:
            self.db.delete(existing)
            self.db.commit()

        document = ArchitectureDocument(
            user_id=user_id,
            original_filename=original_filename,
            file_path=file_path,
            file_hash=file_hash,
            file_size_bytes=file_size_bytes,
            mime_type=mime_type,
            status=status,
            current_stage=stage,
            progress_percent=progress_percent,
            chunks_embedded=False,
            warnings_count=0,
        )
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def update_document_state(
        self,
        document: ArchitectureDocument,
        *,
        status: str | None = None,
        stage: str | None = None,
        progress_percent: int | None = None,
        raw_text: str | None = None,
        profile_confidence: float | None = None,
        document_class: str | None = None,
        document_class_confidence: float | None = None,
        error_message: str | None = None,
        warning_summary: str | None = None,
        warnings_count: int | None = None,
        chunks_embedded: bool | None = None,
        clear_error: bool = False,
        clear_warning_summary: bool = False,
    ) -> ArchitectureDocument:
        values: dict[str, object] = {}
        if status is not None:
            values["status"] = status
        if stage is not None:
            values["current_stage"] = stage
        if progress_percent is not None:
            values["progress_percent"] = progress_percent
        if raw_text is not None:
            values["raw_text"] = raw_text
        if profile_confidence is not None:
            values["profile_confidence"] = profile_confidence
        if document_class is not None:
            values["document_class"] = document_class
        if document_class_confidence is not None:
            values["document_class_confidence"] = document_class_confidence
        if error_message is not None:
            values["error_message"] = error_message
        if warning_summary is not None:
            values["warning_summary"] = warning_summary
        if warnings_count is not None:
            values["warnings_count"] = warnings_count
        if chunks_embedded is not None:
            values["chunks_embedded"] = chunks_embedded
        if clear_error:
            values["error_message"] = None
        if clear_warning_summary:
            values["warning_summary"] = None

        values["updated_at"] = datetime.now(UTC)
        result = self.db.execute(
            update(ArchitectureDocument).where(ArchitectureDocument.id == document.id).values(**values)
        )
        if result.rowcount != 1:
            self.db.rollback()
            raise ArchitectureDocumentMissingError(
                f"Architecture document '{document.id}' no longer exists while updating state"
            )

        self.db.commit()
        refreshed = self.get_document_by_id(document.id)
        if refreshed is None:
            raise ArchitectureDocumentMissingError(
                f"Architecture document '{document.id}' disappeared after state update"
            )
        return refreshed

    def replace_profile_graph(self, *, document_id: UUID, user_id: UUID, profile_payload: dict) -> ArchitectureProfile:
        existing_profile = self.get_profile_by_user_id(user_id)
        if existing_profile is not None:
            self.db.delete(existing_profile)
            self.db.commit()

        profile = ArchitectureProfile(
            document_id=document_id,
            user_id=user_id,
            profile_json=profile_payload,
            version=1,
        )
        self.db.add(profile)
        self.db.flush()

        zone_id_map: dict[str, UUID] = {}
        for zone in profile_payload.get("zones", []):
            zone_row = ArchitectureZone(
                profile_id=profile.id,
                zone_name=zone["name"],
                zone_type=zone["zone_type"],
                description=zone.get("description"),
            )
            self.db.add(zone_row)
            self.db.flush()
            zone_id_map[zone["id"]] = zone_row.id

        asset_id_map: dict[str, UUID] = {}
        for asset in profile_payload.get("assets", []):
            zone_db_id = zone_id_map.get(asset["zone_id"])
            if zone_db_id is None:
                continue
            asset_row = ArchitectureAsset(
                zone_id=zone_db_id,
                asset_name=asset["name"],
                asset_type=asset["asset_type"],
                vendor=asset.get("vendor"),
                product=asset.get("product"),
                version=asset.get("version"),
                cpe=asset.get("cpe"),
                criticality=asset.get("criticality", "medium"),
                exposed_services=asset.get("exposed_services"),
            )
            self.db.add(asset_row)
            self.db.flush()
            asset_id_map[asset["id"]] = asset_row.id

        for service in profile_payload.get("services", []):
            asset_db_id = asset_id_map.get(service["asset_id"])
            if asset_db_id is None:
                continue
            service_row = ArchitectureService(
                asset_id=asset_db_id,
                service_name=service["service_name"],
                protocol=service.get("protocol"),
                port=service.get("port"),
                is_exposed=service.get("is_exposed", False),
            )
            self.db.add(service_row)

        self.db.commit()
        self.db.refresh(profile)
        return profile

    def get_profile_by_user_id(self, user_id: UUID) -> ArchitectureProfile | None:
        stmt = select(ArchitectureProfile).where(ArchitectureProfile.user_id == user_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_profile_by_document_id(self, document_id: UUID) -> ArchitectureProfile | None:
        stmt = select(ArchitectureProfile).where(ArchitectureProfile.document_id == document_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def delete_profile_by_document_id(self, document_id: UUID) -> None:
        profile = self.get_profile_by_document_id(document_id)
        if profile is None:
            return
        self.db.delete(profile)
        self.db.commit()

    def replace_chunks(self, *, document_id: UUID, chunks: list[dict]) -> list[ArchitectureChunk]:
        self.db.execute(delete(ArchitectureChunk).where(ArchitectureChunk.document_id == document_id))
        chunk_rows: list[ArchitectureChunk] = []
        for chunk in chunks:
            row = ArchitectureChunk(
                document_id=document_id,
                chunk_index=chunk["chunk_index"],
                chunk_text=chunk["chunk_text"],
                token_count=chunk["token_count"],
                section_title=chunk.get("section_title"),
                page_number=chunk.get("page_number"),
            )
            self.db.add(row)
            chunk_rows.append(row)

        self.db.commit()
        return chunk_rows

    def get_chunks_for_document(self, document_id: UUID) -> list[ArchitectureChunk]:
        stmt = (
            select(ArchitectureChunk)
            .where(ArchitectureChunk.document_id == document_id)
            .order_by(ArchitectureChunk.chunk_index.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def set_chunk_point_ids(self, *, document_id: UUID, point_ids_by_chunk_index: dict[int, str]) -> None:
        chunk_rows = self.get_chunks_for_document(document_id)
        for row in chunk_rows:
            point_id = point_ids_by_chunk_index.get(row.chunk_index)
            if point_id is not None:
                row.qdrant_point_id = point_id
                self.db.add(row)
        self.db.commit()

    def delete_document(self, document: ArchitectureDocument) -> None:
        self.db.delete(document)
        self.db.commit()
