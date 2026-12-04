"""Repository for Stage-4 CVE enrichment persistence."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import TypedDict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.cti.models import Cve


class CveUpsertInput(TypedDict):
    cve_id: str
    description: str | None
    cvss_base_score: float | None
    cvss_severity: str | None
    epss_score: float | None
    epss_percentile: float | None
    in_kev: bool
    kev_date_added: date | None
    nvd_last_modified: datetime | None
    cpe_matches: list[dict] | None
    nvd_provenance: dict | None
    epss_provenance: dict | None
    kev_provenance: dict | None


class CveRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_cve_id(self, *, cve_id: str) -> Cve | None:
        stmt = select(Cve).where(Cve.cve_id == cve_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_all(self) -> list[Cve]:
        stmt = select(Cve).order_by(Cve.updated_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def upsert(self, *, payload: CveUpsertInput, commit: bool = False) -> Cve:
        existing = self.get_by_cve_id(cve_id=payload["cve_id"])
        if existing is None:
            row = Cve(**payload)
            self.db.add(row)
            if commit:
                self.db.commit()
                self.db.refresh(row)
            else:
                self.db.flush()
            return row

        existing.description = payload["description"]
        existing.cvss_base_score = payload["cvss_base_score"]
        existing.cvss_severity = payload["cvss_severity"]
        existing.epss_score = payload["epss_score"]
        existing.epss_percentile = payload["epss_percentile"]
        existing.in_kev = payload["in_kev"]
        existing.kev_date_added = payload["kev_date_added"]
        existing.nvd_last_modified = payload["nvd_last_modified"]
        existing.cpe_matches = payload["cpe_matches"]
        existing.nvd_provenance = payload["nvd_provenance"]
        existing.epss_provenance = payload["epss_provenance"]
        existing.kev_provenance = payload["kev_provenance"]
        existing.updated_at = datetime.now(UTC)
        self.db.add(existing)
        if commit:
            self.db.commit()
            self.db.refresh(existing)
        else:
            self.db.flush()
        return existing
