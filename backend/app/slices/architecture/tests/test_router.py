from app.core.config import settings


ARCH_PREFIX = f"{settings.api_prefix}/architecture"


def test_upload_route_returns_document_metadata(client):
    response = client.post(
        f"{ARCH_PREFIX}/upload",
        files={"file": ("architecture.txt", b"dmz: edge", "text/plain")},
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "uploaded"
    assert body["stage"] == "upload"


def test_template_route_returns_template_payload(client):
    response = client.get(
        f"{ARCH_PREFIX}/template",
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Architecture Extraction Template"
    assert body["suggested_filename"] == "architecture_template_v1.txt"
    assert isinstance(body["checklist"], list)


def test_status_route_returns_observability_fields(client, fake_architecture_service):
    response = client.get(
        f"{ARCH_PREFIX}/status/{fake_architecture_service.document_id}",
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed_partial"
    assert body["warnings_count"] == 1
    assert body["chunks_embedded"] is False


def test_profile_route_returns_canonical_schema(client, fake_architecture_service):
    response = client.get(
        f"{ARCH_PREFIX}/profile/{fake_architecture_service.document_id}",
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["profile"]["zones"][0]["zone_type"] == "internal"
    assert body["profile"]["assets"][0]["asset_type"] == "server"


def test_retry_route_requeues_document(client, fake_architecture_service):
    response = client.post(
        f"{ARCH_PREFIX}/retry/{fake_architecture_service.document_id}",
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "uploaded"
    assert body["progress_percent"] == 5


def test_delete_route_returns_acknowledgement(client, fake_architecture_service):
    response = client.delete(
        f"{ARCH_PREFIX}/{fake_architecture_service.document_id}",
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Architecture document deleted"
