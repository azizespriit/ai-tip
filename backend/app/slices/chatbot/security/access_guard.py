"""Access guard that requires architecture readiness for RAG answers."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.slices.chatbot.repository import ArchitectureGuardRepository


@dataclass(slots=True)
class ArchitectureAccessStatus:
    ready: bool
    document_id: UUID | None
    profile_summary: str | None
    reason: str | None


class ArchitectureAccessGuard:
    def __init__(self, repository: ArchitectureGuardRepository) -> None:
        self.repository = repository

    async def check(self, *, user_id: UUID) -> ArchitectureAccessStatus:
        record = await self.repository.get_readiness_for_user(user_id=user_id)
        if record.document_id is None:
            return ArchitectureAccessStatus(
                ready=False,
                document_id=None,
                profile_summary=None,
                reason="not_uploaded",
            )

        if (
            record.status not in {"completed", "completed_partial"}
            or not record.chunks_embedded
        ):
            return ArchitectureAccessStatus(
                ready=False,
                document_id=record.document_id,
                profile_summary=record.profile_summary,
                reason="not_processed",
            )

        return ArchitectureAccessStatus(
            ready=True,
            document_id=record.document_id,
            profile_summary=record.profile_summary,
            reason=None,
        )

    @staticmethod
    def architecture_required_message() -> str:
        return (
            "I need your architecture document before I can answer architecture questions. "
            "Please upload the architecture file, then ask your question again."
        )
