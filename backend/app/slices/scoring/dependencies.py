"""Dependency wiring for scoring slice."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.db.session import SessionLocal
from app.slices.scoring.repository import ScoringRepository
from app.slices.scoring.service import ScoringService


def get_db_session() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_scoring_repository(db: Session = Depends(get_db_session)) -> ScoringRepository:
    return ScoringRepository(db)


def get_scoring_service(
    repository: ScoringRepository = Depends(get_scoring_repository),
) -> ScoringService:
    return ScoringService(repository)
