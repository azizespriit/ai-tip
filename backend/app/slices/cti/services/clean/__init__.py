"""Stage-2 clean service exports."""

from app.slices.cti.services.clean.boilerplate_detection_service import BoilerplateDetectionService
from app.slices.cti.services.clean.canonical_text_service import CanonicalTextService
from app.slices.cti.services.clean.clean_decision_service import CleanDecisionService
from app.slices.cti.services.clean.content_hash_service import ContentHashService
from app.slices.cti.services.clean.extractor_orchestrator_service import ExtractorOrchestratorService
from app.slices.cti.services.clean.language_detection_service import LanguageDetectionService
from app.slices.cti.services.clean.quality_scoring_service import QualityScoringService
from app.slices.cti.services.clean.source_specific_cleaning_service import SourceSpecificCleaningService
from app.slices.cti.services.clean.stage2_clean_orchestrator import Stage2CleanOrchestrator
from app.slices.cti.services.clean.text_normalization_service import TextNormalizationService
from app.slices.cti.services.clean.truncation_detection_service import TruncationDetectionService

# Legacy re-exports for backward compatibility during transition
from app.slices.cti.services.clean.article_body_extraction_service import (
    CONTENT_KIND_API_PAYLOAD,
    CONTENT_KIND_HTML_ARTICLE,
    CONTENT_KIND_POOR_CONTENT,
    CONTENT_KIND_RSS_SUMMARY,
    ArticleBodyExtractionService,
)
from app.slices.cti.services.clean.content_quality_service import (
    USABILITY_DEGRADED,
    USABILITY_REJECTED,
    USABILITY_USABLE,
    ContentQualityService,
)
from app.slices.cti.services.clean.html_cleaning_service import HtmlCleaningService
from app.slices.cti.services.clean.stage2_clean_pipeline_service import Stage2CleanPipelineService, Stage2RunResult

__all__ = [
    # New services
    "BoilerplateDetectionService",
    "CanonicalTextService",
    "CleanDecisionService",
    "ContentHashService",
    "ExtractorOrchestratorService",
    "LanguageDetectionService",
    "QualityScoringService",
    "SourceSpecificCleaningService",
    "Stage2CleanOrchestrator",
    "TextNormalizationService",
    "TruncationDetectionService",
    # Legacy re-exports
    "ArticleBodyExtractionService",
    "ContentQualityService",
    "HtmlCleaningService",
    "Stage2CleanPipelineService",
    "Stage2RunResult",
    "CONTENT_KIND_API_PAYLOAD",
    "CONTENT_KIND_HTML_ARTICLE",
    "CONTENT_KIND_POOR_CONTENT",
    "CONTENT_KIND_RSS_SUMMARY",
    "USABILITY_DEGRADED",
    "USABILITY_REJECTED",
    "USABILITY_USABLE",
]
