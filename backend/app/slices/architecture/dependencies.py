"""Dependencies for architecture slice."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.db.session import SessionLocal
from app.slices.architecture.repository import ArchitectureRepository
from app.slices.architecture.service import ArchitectureService


def get_db_session() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_architecture_repository(db: Session = Depends(get_db_session)) -> ArchitectureRepository:
    return ArchitectureRepository(db)


def get_architecture_service(
    repository: ArchitectureRepository = Depends(get_architecture_repository),
) -> ArchitectureService:
    return ArchitectureService(repository)
