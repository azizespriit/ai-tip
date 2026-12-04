"""Architecture repository package."""

from app.slices.architecture.repository.architecture_repository import (
    ArchitectureDocumentMissingError,
    ArchitectureRepository,
)

__all__ = ["ArchitectureRepository", "ArchitectureDocumentMissingError"]
