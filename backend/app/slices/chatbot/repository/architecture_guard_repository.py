"""Repository for deterministic architecture access checks."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.slices.architecture.models import ArchitectureDocument, ArchitectureProfile


@dataclass(slots=True)
class ArchitectureReadinessRecord:
    document_id: UUID | None
    status: str | None
    chunks_embedded: bool
    profile_summary: str | None


class ArchitectureGuardRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_readiness_for_user(self, *, user_id: UUID) -> ArchitectureReadinessRecord:
        # Deterministic selection: latest updated document for user.
        stmt = (
            select(ArchitectureDocument, ArchitectureProfile)
            .outerjoin(
                ArchitectureProfile,
                ArchitectureProfile.document_id == ArchitectureDocument.id,
            )
            .where(ArchitectureDocument.user_id == user_id)
            .order_by(desc(ArchitectureDocument.updated_at), desc(ArchitectureDocument.created_at))
            .limit(1)
        )
        row = (await self.db.execute(stmt)).first()
        if row is None:
            return ArchitectureReadinessRecord(
                document_id=None,
                status=None,
                chunks_embedded=False,
                profile_summary=None,
            )

        document: ArchitectureDocument = row[0]
        profile: ArchitectureProfile | None = row[1]

        profile_summary: str | None = None
        if profile is not None:
            payload = profile.profile_json or {}
            summary = payload.get("architecture_summary")
            if isinstance(summary, str) and summary.strip():
                profile_summary = summary.strip()
            else:
                fallback = payload.get("network_segmentation_notes")
                if isinstance(fallback, str) and fallback.strip():
                    profile_summary = fallback.strip()

        return ArchitectureReadinessRecord(
            document_id=document.id,
            status=document.status,
            chunks_embedded=bool(document.chunks_embedded),
            profile_summary=profile_summary,
        )
