"""Router contract tests for chatbot endpoints."""

from __future__ import annotations


def test_create_session(client) -> None:
    response = client.post("/api/v1/chat/sessions", json={"title": "SOC investigation"})
    assert response.status_code == 201
    payload = response.json()
    assert payload["title"] == "SOC investigation"
    assert "session_id" in payload


def test_list_sessions(client) -> None:
    client.post("/api/v1/chat/sessions", json={"title": "Session A"})
    client.post("/api/v1/chat/sessions", json={"title": "Session B"})

    response = client.get("/api/v1/chat/sessions")
    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["total"] == 2
    assert len(payload["items"]) == 2


def test_delete_session(client) -> None:
    created = client.post("/api/v1/chat/sessions", json={"title": "Delete me"}).json()

    response = client.delete(f"/api/v1/chat/sessions/{created['session_id']}")
    assert response.status_code == 200
    assert response.json()["message"] == "Chat session deleted"


def test_send_message_streams_sse_tokens_and_sources(client) -> None:
    created = client.post("/api/v1/chat/sessions", json={"title": "SSE"}).json()

    with client.stream(
        "POST",
        f"/api/v1/chat/sessions/{created['session_id']}/messages",
        json={"content": "What services are exposed in the DMZ?"},
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        body = "".join(chunk for chunk in response.iter_text())

    assert "event: token" in body
    assert "event: sources" in body
    assert "event: done" in body
