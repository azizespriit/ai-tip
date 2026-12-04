"""Service layer for architecture slice."""

from __future__ import annotations

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from time import perf_counter
from uuid import UUID, uuid4
import zipfile

import structlog
from fastapi import UploadFile
from qdrant_client.http import exceptions as qdrant_exceptions

from app.core.common.exceptions import NotFoundError, ValidationAppError
from app.core.config import settings
from app.core.infrastructure.cache.redis_client import redis_client
from app.core.infrastructure.vector.qdrant_client import qdrant_client
from app.slices.architecture.pathing import resolve_architecture_path
from app.slices.architecture.constants import (
    STAGE_UPLOAD,
    STATUS_TO_PROGRESS,
    STATUS_TO_STAGE,
    STATUS_UPLOADED,
)
from app.slices.architecture.repository import ArchitectureDocumentMissingError
from app.slices.architecture.repository import ArchitectureRepository
from app.slices.architecture.schemas import (
    ArchitectureTemplateResponse,
    DeleteResponse,
    ProfileResponse,
    RetryResponse,
    StatusResponse,
    UploadResponse,
)


logger = structlog.get_logger(__name__)

MAX_FILENAME_LENGTH = 255
ARCHITECTURE_TEMPLATE_VERSION = "1.0.0"
ARCHITECTURE_TEMPLATE_CONTENT = """Architecture Name: Example Enterprise Platform
Organization: Example Corp

Overview:
- This document describes the security architecture for the production platform.
- Public entry is isolated from internal business systems and data systems.

Zones:
- Name: Internet Edge
  Type: dmz
  Description: Internet-facing entrypoint protected by WAF and reverse proxy.

- Name: Application
  Type: internal
  Description: Business services and APIs for internal processing.

- Name: Data
  Type: internal
  Description: Sensitive databases with restricted network access.

Assets:
- Zone: Internet Edge
  Asset Name: edge-waf-01
  Asset Type: WAF
  Vendor: ExampleVendor
  Product: WAF Enterprise
  Version: 1.0
  Criticality: critical
  Services:
    - Name: https
      Protocol: TCP
      Port: 443
      Exposed: true

- Zone: Application
  Asset Name: app-api-01
  Asset Type: api_gateway
  Vendor: ExampleVendor
  Product: API Gateway
  Version: 2.0
  Criticality: high
  Services:
    - Name: https
      Protocol: TCP
      Port: 8443
      Exposed: false

- Zone: Data
  Asset Name: db-main-01
  Asset Type: database
  Vendor: PostgreSQL
  Product: PostgreSQL
  Version: 16
  Criticality: critical
  Services:
    - Name: postgresql
      Protocol: TCP
      Port: 5432
      Exposed: false

Flows:
- Internet -> edge-waf-01 -> app-api-01 (HTTPS)
- app-api-01 -> db-main-01 (TCP 5432)

Security Controls:
- WAF
- mTLS
- Network segmentation
- Least privilege access
- Centralized logging to SIEM
"""
ARCHITECTURE_TEMPLATE_CHECKLIST = [
    "Define clear zone names and allowed traffic boundaries.",
    "List each asset with type, vendor/product/version, and criticality.",
    "Add service protocol/port and whether the service is internet exposed.",
    "Include explicit flows between assets using source -> destination format.",
    "Document evidence-backed security controls applied in each zone.",
]


class ArchitectureService:
    def __init__(self, repository: ArchitectureRepository) -> None:
        self.repository = repository
        self.max_upload_size_bytes = settings.max_upload_size_mb * 1024 * 1024
        self.allowed_mime_types = set(settings.allowed_upload_mime_list)
        self.backend_root = Path(__file__).resolve().parents[3]
        upload_root = Path(settings.upload_dir)
        if not upload_root.is_absolute():
            upload_root = self.backend_root / upload_root
        self.upload_root = upload_root.resolve() / "architecture"

    async def upload_document(self, *, user_id: UUID, upload: UploadFile) -> UploadResponse:
        log = logger.bind(user_id=str(user_id), filename=upload.filename)
        log.info(
            "architecture_upload_received",
            content_type=upload.content_type,
        )

        t_start = perf_counter()

        content = await upload.read()
        if not content:
            log.warning("architecture_upload_rejected_empty_file")
            raise ValidationAppError(detail="Uploaded file is empty", error_code="ARCH_FILE_EMPTY")
        if len(content) > self.max_upload_size_bytes:
            log.warning(
                "architecture_upload_rejected_file_too_large",
                size_bytes=len(content),
                limit_bytes=self.max_upload_size_bytes,
            )
            raise ValidationAppError(
                detail=f"File exceeds {settings.max_upload_size_mb} MB limit",
                error_code="ARCH_FILE_TOO_LARGE",
            )

        detected_mime = self._detect_mime_type(content)
        if detected_mime not in self.allowed_mime_types:
            log.warning(
                "architecture_upload_rejected_unsupported_mime",
                detected_mime=detected_mime,
                allowed=list(self.allowed_mime_types),
            )
            raise ValidationAppError(
                detail=f"Unsupported file type: {detected_mime}",
                error_code="ARCH_UNSUPPORTED_FILE_TYPE",
            )

        log.info(
            "architecture_upload_validated",
            size_bytes=len(content),
            detected_mime=detected_mime,
        )

        existing = self.repository.get_document_by_user_id(user_id)
        if existing is not None:
            log.info(
                "architecture_upload_replacing_existing",
                existing_document_id=str(existing.id),
                existing_filename=existing.original_filename,
            )
            self._safe_remove_file(existing.file_path)
            collection_name = self._collection_name(user_id)
            try:
                qdrant_client.delete_collection(collection_name=collection_name)
                log.debug("architecture_upload_qdrant_collection_deleted", collection=collection_name)
            except qdrant_exceptions.UnexpectedResponse:
                pass

        original_filename = Path(upload.filename or "architecture_upload").name[:MAX_FILENAME_LENGTH]
        file_hash = sha256(content).hexdigest()
        extension = self._extension_for_mime(detected_mime)

        user_dir = self.upload_root / str(user_id)
        user_dir.mkdir(parents=True, exist_ok=True)
        stored_file_path = user_dir / f"{uuid4().hex}{extension}"
        stored_file_path.write_bytes(content)

        log.debug(
            "architecture_upload_file_persisted",
            stored_path=str(stored_file_path),
            file_hash=file_hash,
        )

        # Keep DB path portable across host and container runtimes.
        stored_file_path_resolved = stored_file_path.resolve()
        try:
            db_file_path = str(stored_file_path_resolved.relative_to(self.backend_root).as_posix())
        except ValueError:
            db_file_path = stored_file_path_resolved.as_posix()

        document = self.repository.create_or_replace_document(
            user_id=user_id,
            original_filename=original_filename,
            file_path=db_file_path,
            file_hash=file_hash,
            file_size_bytes=len(content),
            mime_type=detected_mime,
            status=STATUS_UPLOADED,
            stage=STAGE_UPLOAD,
            progress_percent=STATUS_TO_PROGRESS[STATUS_UPLOADED],
        )

        log.info(
            "architecture_upload_document_created",
            document_id=str(document.id),
            status=document.status,
            stage=document.current_stage,
        )

        from app.slices.architecture.workers import process_architecture_document

        process_architecture_document.send(str(document.id))

        log.info(
            "architecture_upload_job_dispatched",
            document_id=str(document.id),
            elapsed_ms=round((perf_counter() - t_start) * 1000),
        )

        return UploadResponse(
            document_id=document.id,
            status=document.status,
            stage=document.current_stage,
            progress_percent=document.progress_percent,
        )

    async def get_status(self, *, user_id: UUID, document_id: UUID) -> StatusResponse:
        document = self.repository.get_document_by_id_for_user(document_id=document_id, user_id=user_id)
        if document is None:
            raise NotFoundError(detail="Architecture document not found", error_code="ARCH_DOC_NOT_FOUND")

        profile_available = self.repository.get_profile_by_document_id(document.id) is not None
        stage = document.current_stage or STATUS_TO_STAGE.get(document.status, STAGE_UPLOAD)

        return StatusResponse(
            document_id=document.id,
            status=document.status,
            stage=stage,
            progress_percent=document.progress_percent,
            profile_available=profile_available,
            chunks_embedded=document.chunks_embedded,
            warnings_count=document.warnings_count,
            warning_summary=document.warning_summary,
            error_summary=document.error_message,
            document_class=document.document_class,
            document_class_confidence=document.document_class_confidence,
            file_size_bytes=document.file_size_bytes or 0,
            mime_type=document.mime_type or "unknown",
            original_filename=document.original_filename or "",
            updated_at=document.updated_at,
            created_at=document.created_at,
        )

    async def get_profile(self, *, user_id: UUID, document_id: UUID) -> ProfileResponse:
        document = self.repository.get_document_by_id_for_user(document_id=document_id, user_id=user_id)
        if document is None:
            raise NotFoundError(detail="Architecture document not found", error_code="ARCH_DOC_NOT_FOUND")

        profile = self.repository.get_profile_by_document_id(document.id)
        if profile is None:
            raise NotFoundError(
                detail="Architecture profile is not available yet",
                error_code="ARCH_PROFILE_NOT_READY",
            )

        return ProfileResponse(
            document_id=document.id,
            status=document.status,
            profile=profile.profile_json,
        )

    async def delete_document(self, *, user_id: UUID, document_id: UUID) -> DeleteResponse:
        document = self.repository.get_document_by_id_for_user(document_id=document_id, user_id=user_id)
        if document is None:
            raise NotFoundError(detail="Architecture document not found", error_code="ARCH_DOC_NOT_FOUND")

        self._safe_remove_file(document.file_path)
        self.repository.delete_document(document)

        collection_name = self._collection_name(user_id)
        try:
            qdrant_client.delete_collection(collection_name=collection_name)
        except qdrant_exceptions.UnexpectedResponse:
            # Collection might not exist yet.
            pass

        return DeleteResponse(message="Architecture document deleted")

    async def retry_document(self, *, user_id: UUID, document_id: UUID) -> RetryResponse:
        document = self.repository.get_document_by_id_for_user(document_id=document_id, user_id=user_id)
        if document is None:
            raise NotFoundError(detail="Architecture document not found", error_code="ARCH_DOC_NOT_FOUND")

        log = logger.bind(
            user_id=str(user_id),
            document_id=str(document_id),
            previous_status=document.status,
        )
        log.info("architecture_retry_initiated")

        # Unstick retries after worker restarts/crashes that can leave an orphaned Redis lock.
        redis_client.delete(f"architecture:process:{document.id}")
        log.debug("architecture_retry_lock_cleared")

        # Ensure stale profile data from a previous run is not returned during retry.
        self.repository.delete_profile_by_document_id(document.id)

        try:
            self.repository.update_document_state(
                document,
                status=STATUS_UPLOADED,
                stage=STAGE_UPLOAD,
                progress_percent=STATUS_TO_PROGRESS[STATUS_UPLOADED],
                warning_summary=None,
                warnings_count=0,
                chunks_embedded=False,
                clear_error=True,
                clear_warning_summary=True,
            )
        except ArchitectureDocumentMissingError as exc:
            raise NotFoundError(detail="Architecture document not found", error_code="ARCH_DOC_NOT_FOUND") from exc

        from app.slices.architecture.workers import process_architecture_document

        process_architecture_document.send(str(document.id))
        log.info("architecture_retry_job_dispatched")

        refreshed = self.repository.get_document_by_id(document.id)
        if refreshed is None:
            raise NotFoundError(detail="Architecture document not found", error_code="ARCH_DOC_NOT_FOUND")

        return RetryResponse(
            document_id=refreshed.id,
            status=refreshed.status,
            stage=refreshed.current_stage,
            progress_percent=refreshed.progress_percent,
        )

    async def get_template(self) -> ArchitectureTemplateResponse:
        return ArchitectureTemplateResponse(
            name="Architecture Extraction Template",
            version=ARCHITECTURE_TEMPLATE_VERSION,
            suggested_filename="architecture_template_v1.txt",
            mime_type="text/plain",
            description=(
                "Template to describe zones, assets, services, flows, and security controls "
                "for architecture extraction."
            ),
            checklist=ARCHITECTURE_TEMPLATE_CHECKLIST,
            content=ARCHITECTURE_TEMPLATE_CONTENT,
        )

    def _collection_name(self, user_id: UUID) -> str:
        return f"arch_{user_id}"

    @staticmethod
    def _safe_remove_file(path: str) -> None:
        file_path = resolve_architecture_path(path)
        if file_path.exists() and file_path.is_file():
            file_path.unlink(missing_ok=True)

    @staticmethod
    def _extension_for_mime(mime_type: str) -> str:
        if mime_type == "application/pdf":
            return ".pdf"
        if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            return ".docx"
        return ".txt"

    @staticmethod
    def _detect_mime_type(content: bytes) -> str:
        if content.startswith(b"%PDF-"):
            return "application/pdf"

        if content.startswith(b"PK\x03\x04"):
            if ArchitectureService._is_docx_payload(content):
                return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

        try:
            content.decode("utf-8")
            return "text/plain"
        except UnicodeDecodeError as exc:
            raise ValidationAppError(
                detail="Unsupported file format. Accepted formats: PDF, DOCX, TXT",
                error_code="ARCH_UNSUPPORTED_FILE_TYPE",
            ) from exc

    @staticmethod
    def _is_docx_payload(content: bytes) -> bool:
        try:
            with zipfile.ZipFile(BytesIO(content), "r") as archive:
                names = set(archive.namelist())
                return "word/document.xml" in names
        except zipfile.BadZipFile:
            return False
