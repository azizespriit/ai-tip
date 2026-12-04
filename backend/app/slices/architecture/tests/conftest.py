from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.slices.architecture.dependencies import get_architecture_service
from app.slices.architecture.schemas import (
    ArchitectureTemplateResponse,
    CanonicalArchitectureProfile,
    DeleteResponse,
    ProfileResponse,
    RetryResponse,
    StatusResponse,
    UploadResponse,
)
from app.slices.auth.routers.dependencies import get_current_user


class FakeArchitectureService:
    def __init__(self) -> None:
        self.user_id = uuid4()
        self.document_id = uuid4()

    async def upload_document(self, *, user_id, upload):
        return UploadResponse(
            document_id=self.document_id,
            status="uploaded",
            stage="upload",
            progress_percent=5,
        )

    async def get_status(self, *, user_id, document_id):
        now = datetime.now(UTC)
        return StatusResponse(
            document_id=document_id,
            status="completed_partial",
            stage="finalize",
            progress_percent=100,
            profile_available=True,
            chunks_embedded=False,
            warnings_count=1,
            warning_summary="Embedding pipeline failed",
            error_summary=None,
            document_class="semi_structured",
            document_class_confidence=0.76,
            updated_at=now,
            created_at=now,
        )

    async def get_profile(self, *, user_id, document_id):
        profile = CanonicalArchitectureProfile(
            organization_name="Acme",
            architecture_summary="Extracted",
            technologies=["server"],
            security_controls=["Firewall"],
            network_segmentation_notes="Detected zones: Internal",
            zones=[
                {
                    "id": "z1",
                    "name": "Internal",
                    "zone_type": "internal",
                    "description": None,
                    "evidence": ["test"],
                }
            ],
            assets=[
                {
                    "id": "a1",
                    "zone_id": "z1",
                    "name": "App Server",
                    "asset_type": "server",
                    "vendor": None,
                    "product": None,
                    "version": None,
                    "criticality": "medium",
                    "evidence": ["test"],
                }
            ],
            services=[
                {
                    "id": "s1",
                    "asset_id": "a1",
                    "service_name": "HTTPS",
                    "protocol": "TCP",
                    "port": 443,
                    "is_exposed": True,
                    "evidence": ["test"],
                }
            ],
        )
        return ProfileResponse(document_id=document_id, status="completed", profile=profile)

    async def retry_document(self, *, user_id, document_id):
        return RetryResponse(
            document_id=document_id,
            status="uploaded",
            stage="upload",
            progress_percent=5,
        )

    async def delete_document(self, *, user_id, document_id):
        return DeleteResponse(message="Architecture document deleted")

    async def get_template(self):
        return ArchitectureTemplateResponse(
            name="Architecture Extraction Template",
            version="1.0.0",
            suggested_filename="architecture_template_v1.txt",
            mime_type="text/plain",
            description="Template description",
            checklist=["zones", "assets"],
            content="Architecture Name: Example",
        )


@pytest.fixture
def fake_architecture_service() -> FakeArchitectureService:
    return FakeArchitectureService()


@pytest.fixture
def client(fake_architecture_service: FakeArchitectureService):
    async def _current_user_override():
        return type("CurrentUser", (), {"id": fake_architecture_service.user_id, "role": "analyst"})()

    app.dependency_overrides[get_architecture_service] = lambda: fake_architecture_service
    app.dependency_overrides[get_current_user] = _current_user_override

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
