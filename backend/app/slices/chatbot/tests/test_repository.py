"""Repository unit tests for chatbot persistence behavior."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

from app.slices.chatbot.repository.chatbot_repository import ChatbotRepository


class FakeDB:
    def __init__(self) -> None:
        self.added = []
        self.committed = False
        self.refreshed = []

    def add(self, item):
        self.added.append(item)

    def commit(self):
        self.committed = True

    def refresh(self, item):
        self.refreshed.append(item)


def test_create_message_keeps_title_unchanged() -> None:
    repository = ChatbotRepository(db=FakeDB())
    session = SimpleNamespace(
        id=uuid4(), title=None, message_count=0, updated_at=datetime.now(UTC)
    )

    repository.db.add = lambda *_: None
    repository.db.commit = lambda: None
    repository.db.refresh = lambda *_: None

    message = repository.create_message(
        session=session, role="user", content="  investigate dmz exposure  "
    )

    assert message.content == "investigate dmz exposure"
    assert session.title is None
    assert session.message_count == 1


def test_update_session_title_sets_value() -> None:
    repository = ChatbotRepository(db=FakeDB())
    session = SimpleNamespace(
        id=uuid4(),
        title=None,
        message_count=0,
        updated_at=datetime.now(UTC),
    )

    repository.db.add = lambda *_: None
    repository.db.commit = lambda: None
    repository.db.refresh = lambda *_: None

    repository.update_session_title(session=session, title="DMZ exposed services")

    assert session.title == "DMZ exposed services"
