"""Router tests for CTI Stage-1 endpoints."""

from __future__ import annotations

from uuid import uuid4

from app.slices.cti.api.handlers import ingest_handler


def test_list_sources(client) -> None:
    response = client.get("/api/v1/cti/sources", headers={"Authorization": "Bearer anything"})
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["items"]) == 1
    assert payload["items"][0]["name"] == "The Hacker News"


def test_create_source(client) -> None:
    response = client.post(
        "/api/v1/cti/sources",
        json={
            "name": "Krebs on Security",
            "source_type": "rss",
            "url": "https://krebsonsecurity.com/feed/",
            "trust_level": "high",
            "fetch_interval": 3600,
            "is_active": True,
        },
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["name"] == "Krebs on Security"
    assert payload["source_type"] == "rss"
    assert payload["api_subtype"] is None


def test_create_api_source_requires_subtype(client) -> None:
    response = client.post(
        "/api/v1/cti/sources",
        json={
            "name": "CISA KEV",
            "source_type": "api",
            "url": "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
            "trust_level": "high",
            "fetch_interval": 21600,
            "is_active": True,
        },
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 422


def test_create_api_source_with_subtype(client) -> None:
    response = client.post(
        "/api/v1/cti/sources",
        json={
            "name": "CISA KEV",
            "source_type": "api",
            "api_subtype": "kev",
            "url": "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
            "trust_level": "high",
            "fetch_interval": 21600,
            "is_active": True,
        },
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["source_type"] == "api"
    assert payload["api_subtype"] == "kev"


def test_update_source(client, fake_source_management_service) -> None:
    source_id = next(iter(fake_source_management_service.items.keys()))
    response = client.patch(
        f"/api/v1/cti/sources/{source_id}",
        json={"is_active": False, "fetch_interval": 7200},
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["is_active"] is False
    assert payload["fetch_interval"] == 7200


def test_delete_source(client, fake_source_management_service) -> None:
    source_id = next(iter(fake_source_management_service.items.keys()))
    response = client.delete(
        f"/api/v1/cti/sources/{source_id}",
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Source deleted"
    assert source_id not in fake_source_management_service.items


def test_trigger_ingest_enqueues_due_sources(client, monkeypatch) -> None:
    sent: list[str] = []
    monkeypatch.setattr(ingest_handler.run_cti_source_fetch, "send", lambda source_id: sent.append(source_id))

    response = client.post(
        "/api/v1/cti/ingest",
        json={},
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 202
    payload = response.json()
    assert payload["enqueued_sources"] == 2
    assert len(sent) == 2


def test_trigger_ingest_specific_source(client, monkeypatch) -> None:
    sent: list[str] = []
    monkeypatch.setattr(ingest_handler.run_cti_source_fetch, "send", lambda source_id: sent.append(source_id))
    source_id = str(uuid4())

    response = client.post(
        "/api/v1/cti/ingest",
        json={"source_id": source_id},
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 202
    payload = response.json()
    assert payload["enqueued_sources"] == 1
    assert sent == [source_id]


def test_list_ingestion_jobs(client) -> None:
    response = client.get(
        "/api/v1/cti/jobs",
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["items"]) == 1
    assert payload["items"][0]["job_type"] == "fetch"
    assert payload["items"][0]["status"] == "running"


def test_list_articles(client) -> None:
    response = client.get(
        "/api/v1/cti/articles?page=1&page_size=20",
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["page"] == 1
    assert payload["page_size"] == 20
    assert payload["items"][0]["title"] == "Critical ransomware campaign observed"


def test_get_article_detail(client, fake_article_detail_service) -> None:
    response = client.get(
        f"/api/v1/cti/articles/{fake_article_detail_service.article_id}",
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == str(fake_article_detail_service.article_id)
    assert payload["title"] == "Critical ransomware campaign observed"
    assert isinstance(payload["iocs"], list)


def test_get_article_summary(client, fake_article_detail_service) -> None:
    response = client.get(
        f"/api/v1/cti/articles/{fake_article_detail_service.article_id}/summary",
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["article_id"] == str(fake_article_detail_service.article_id)
    assert payload["model_name"] == "extractive-summary-v1"


def test_generate_article_summary(client, fake_article_detail_service) -> None:
    response = client.post(
        f"/api/v1/cti/articles/{fake_article_detail_service.article_id}/summary/generate?force=true",
        headers={"Authorization": "Bearer anything"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "Summary is available" in payload["message"]
