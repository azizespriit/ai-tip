"""Stage-3 extract service exports."""

# -- Sub-packages (new) --
from app.slices.cti.services.extract.ioc import IocDecisionService
from app.slices.cti.services.extract.entity import ThreatEntityExtractionService
from app.slices.cti.services.extract.classification import ArticleClassificationService as NewArticleClassificationService
from app.slices.cti.services.extract.attack import AttackMappingService as NewAttackMappingService

# -- Orchestration (new) --
from app.slices.cti.services.extract.stage3_extract_orchestrator import (
    Stage3ExtractOrchestrator,
    Stage3ExtractRequest,
    Stage3RunResult,
)
from app.slices.cti.services.extract.stage3_persistence_service import Stage3PersistenceService

__all__ = [
    # New sub-packages
    "IocDecisionService",
    "ThreatEntityExtractionService",
    "NewArticleClassificationService",
    "NewAttackMappingService",
    # New orchestration
    "Stage3ExtractOrchestrator",
    "Stage3ExtractRequest",
    "Stage3RunResult",
    "Stage3PersistenceService",
]
