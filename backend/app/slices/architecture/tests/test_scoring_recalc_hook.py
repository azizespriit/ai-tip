from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

from app.slices.architecture import workers as architecture_workers


def test_architecture_worker_dispatches_scoring_recalc_after_profile_replace(monkeypatch) -> None:
    user_id = uuid4()
    document_id = uuid4()
    document = SimpleNamespace(
        id=document_id,
        user_id=user_id,
        original_filename="arch.txt",
        file_size_bytes=128,
        mime_type="text/plain",
        file_path="uploads/architecture/test.txt",
    )
    dispatched: list[dict] = []

    class _FakeDb:
        def rollback(self):
            return None

        def close(self):
            return None

    class _FakeRepository:
        def __init__(self, db):  # noqa: ANN001
            self.db = db

        def get_document_by_id(self, _doc_id):  # noqa: ANN001
            return document

        def delete_profile_by_document_id(self, _doc_id):  # noqa: ANN001
            return None

        def update_document_state(self, *args, **kwargs):  # noqa: ANN002, ANN003, ARG002
            return document

        def replace_profile_graph(self, *, document_id, user_id, profile_payload):  # noqa: ANN001, ARG002
            return {"ok": True}

        def replace_chunks(self, *, document_id, chunks):  # noqa: ANN001, ARG002
            return []

        def set_chunk_point_ids(self, *, document_id, point_ids_by_chunk_index):  # noqa: ANN001, ARG002
            return None

    canonical_profile = {
        "zones": [{"id": "z1", "name": "DMZ", "zone_type": "dmz"}],
        "assets": [{"id": "a1", "zone_id": "z1", "name": "API", "asset_type": "api_gateway"}],
        "services": [{"id": "s1", "asset_id": "a1", "service_name": "https", "protocol": "TCP", "port": 443}],
        "flows": [],
    }

    monkeypatch.setattr(architecture_workers, "SessionLocal", lambda: _FakeDb())
    monkeypatch.setattr(architecture_workers, "ArchitectureRepository", _FakeRepository)
    monkeypatch.setattr(architecture_workers.redis_client, "set", lambda *args, **kwargs: True)
    monkeypatch.setattr(architecture_workers.redis_client, "delete", lambda *args, **kwargs: 1)
    monkeypatch.setattr(architecture_workers, "extract_text", lambda *args, **kwargs: "architecture sample text")
    monkeypatch.setattr(
        architecture_workers,
        "run_qwen_staged_extraction",
        lambda *args, **kwargs: (canonical_profile, "structured", 0.93, [], False),
    )
    monkeypatch.setattr(architecture_workers, "chunk_text", lambda *args, **kwargs: [])
    monkeypatch.setattr(architecture_workers, "get_shared_embedder", lambda: None)
    monkeypatch.setattr(
        "app.slices.scoring.workers.recalculate_user_scores.send",
        lambda **kwargs: dispatched.append(kwargs),
    )

    architecture_workers.process_architecture_document(document_id=str(document_id))

    assert len(dispatched) == 1
    assert dispatched[0]["user_id"] == str(user_id)
    assert dispatched[0]["trigger"] == "architecture_profile_reupload"
