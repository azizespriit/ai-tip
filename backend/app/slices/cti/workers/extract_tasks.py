"""Stage-3 extract actor and Stage3→Stage4 handoff."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

import dramatiq
import structlog

from app.core.config import settings
from app.core.db.session import SessionLocal
from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401
from app.slices.cti.clients import AttackBertClient, ClassifierClient, SecureBertClient
from app.slices.cti.repositories import (
    ArticleAttackRepository,
    ArticleRepository,
    ArticleTagRepository,
    EntityRepository,
    IngestionJobEventRepository,
    IngestionJobRepository,
    IocRepository,
)
from app.slices.cti.services.extract.attack import (
    AttackCorpusEmbedderService,
    AttackDecisionService,
    AttackEvidenceService,
    AttackKnowledgeBaseService,
    AttackMappingService,
    SmetRetrievalService,
    SmetScoringService,
    SmetSentenceService,
)
from app.slices.cti.services.extract.classification import (
    ArticleClassificationService,
    ClassificationTaxonomyService,
    DeterministicClassifierFallbackService,
)
from app.slices.cti.services.extract.entity import (
    EntityChunkingService,
    EntityNormalizationService,
    EntitySpanMergeService,
    ThreatEntityExtractionService,
    ThreatEntityFallbackService,
)
from app.slices.cti.services.extract.ioc import (
    IocDecisionService,
    IocExtractionService,
    IocNormalizationService,
    IocPatternRegistry,
    IocRefangService,
    IocValidationService,
    IocWhitelistService,
)
from app.slices.cti.services.extract.stage3_extract_orchestrator import (
    Stage3ExtractOrchestrator,
    Stage3ExtractRequest,
)
from app.slices.cti.services.extract.stage3_persistence_service import Stage3PersistenceService
from app.slices.cti.services.orchestration import ArticlePipelineService
from app.slices.cti.workers.queues import PROCESSING_QUEUE

logger = structlog.get_logger(__name__)


def _build_orchestrator(db) -> Stage3ExtractOrchestrator:
    """Wire all Stage-3 services with DI."""
    # -- Repositories --
    article_repo = ArticleRepository(db)
    job_repo = IngestionJobRepository(db)
    event_repo = IngestionJobEventRepository(db)
    ioc_repo = IocRepository(db)
    entity_repo = EntityRepository(db)
    tag_repo = ArticleTagRepository(db)
    attack_repo = ArticleAttackRepository(db)

    # -- IOC sub-pipeline --
    pattern_registry = IocPatternRegistry()
    ioc_decision = IocDecisionService(
        refang_service=IocRefangService(),
        extraction_service=IocExtractionService(
            pattern_registry=pattern_registry,
            context_window=settings.cti_stage3_ioc_context_window,
        ),
        normalization_service=IocNormalizationService(),
        validation_service=IocValidationService(),
        whitelist_service=IocWhitelistService(
            whitelist_domains=settings.ioc_whitelist_domain_set,
            whitelist_ips=settings.ioc_whitelist_ip_set,
            whitelist_email_domains=settings.ioc_whitelist_email_domain_set,
        ),
    )

    # -- Entity sub-pipeline --
    securebert = SecureBertClient(
        model_name=settings.cti_stage3_securebert_model,
        timeout_seconds=settings.cti_stage3_securebert_timeout_seconds,
        batch_size=settings.cti_stage3_securebert_batch_size,
    )
    entity_extraction = ThreatEntityExtractionService(
        securebert_client=securebert,
        chunking_service=EntityChunkingService(),
        span_merge_service=EntitySpanMergeService(),
        normalization_service=EntityNormalizationService(),
        fallback_service=ThreatEntityFallbackService(),
        confidence_threshold=settings.cti_stage3_securebert_confidence_threshold,
        review_threshold=settings.cti_stage3_securebert_review_threshold,
    )

    # -- Classification sub-pipeline --
    classifier = ClassifierClient(
        model_name=settings.cti_stage3_classifier_model,
        timeout_seconds=settings.cti_stage3_classifier_timeout_seconds,
    )
    classification = ArticleClassificationService(
        classifier_client=classifier,
        taxonomy_service=ClassificationTaxonomyService(),
        fallback_service=DeterministicClassifierFallbackService(),
        confidence_threshold=settings.cti_stage3_classifier_confidence_threshold,
        top_k=settings.cti_stage3_classifier_top_k,
        hypothesis_template=settings.cti_stage3_classifier_hypothesis_template,
        multi_label=settings.cti_stage3_classifier_multi_label,
        max_input_length=settings.cti_stage3_classifier_max_input_length,
    )

    # -- ATT&CK sub-pipeline --
    corpus_path = Path(settings.cti_stage3_attack_corpus_path)
    if not corpus_path.is_absolute():
        corpus_path = Path(__file__).resolve().parents[1] / corpus_path

    knowledge_base = AttackKnowledgeBaseService(corpus_path)
    attack_bert = AttackBertClient(
        model_name=settings.cti_stage3_attack_bert_model,
        batch_size=settings.cti_stage3_attack_embedding_batch_size,
    )
    corpus_embedder = AttackCorpusEmbedderService(knowledge_base, attack_bert)

    attack_mapping = AttackMappingService(
        sentence_service=SmetSentenceService(),
        retrieval_service=SmetRetrievalService(
            client=attack_bert,
            corpus_embedder=corpus_embedder,
            knowledge_base=knowledge_base,
            top_k=settings.cti_stage3_attack_top_k_retrieval,
        ),
        scoring_service=SmetScoringService(),
        evidence_service=AttackEvidenceService(
            knowledge_base,
            context_window=settings.cti_stage3_attack_keyword_evidence_window,
        ),
        decision_service=AttackDecisionService(
            min_semantic_confidence=settings.cti_stage3_attack_min_semantic_confidence,
            min_keyword_confidence=settings.cti_stage3_attack_min_keyword_confidence,
            source_model=settings.cti_stage3_attack_bert_model,
            attack_version=knowledge_base.attack_version,
        ),
    )

    # -- Persistence --
    persistence = Stage3PersistenceService(
        db=db,
        article_repository=article_repo,
        ioc_repository=ioc_repo,
        entity_repository=entity_repo,
        article_tag_repository=tag_repo,
        article_attack_repository=attack_repo,
    )

    return Stage3ExtractOrchestrator(
        article_repository=article_repo,
        ingestion_job_repository=job_repo,
        ingestion_job_event_repository=event_repo,
        persistence_service=persistence,
        ioc_decision_service=ioc_decision,
        entity_extraction_service=entity_extraction,
        article_classification_service=classification,
        attack_mapping_service=attack_mapping,
        article_pipeline_service=ArticlePipelineService(),
    )


@dramatiq.actor(queue_name=PROCESSING_QUEUE, max_retries=2, min_backoff=60_000, max_backoff=600_000, time_limit=1_800_000)
def stage3_extract_article(
    *,
    article_id: str,
    source_id: str,
    artifact_id: str,
    canonical_url: str,
    content_hash: str,
    language: str,
    word_count: int,
    paragraph_count: int,
    is_probably_truncated: bool,
    usability_decision: str,
    cleaned_content: str,
    content_kind: str,
    cleaner_provenance: dict,
) -> None:
    db = SessionLocal()
    try:
        orchestrator = _build_orchestrator(db)
        result = orchestrator.run(
            Stage3ExtractRequest(
                article_id=UUID(article_id),
                source_id=UUID(source_id),
                artifact_id=UUID(artifact_id),
                canonical_url=canonical_url,
                content_hash=content_hash,
                language=language,
                word_count=word_count,
                paragraph_count=paragraph_count,
                is_probably_truncated=is_probably_truncated,
                usability_decision=usability_decision,
                cleaned_content=cleaned_content,
                content_kind=content_kind,
                cleaner_provenance=cleaner_provenance or {},
            )
        )
        logger.info(
            "cti_stage3_extract_completed",
            article_id=article_id,
            source_id=source_id,
            artifact_id=artifact_id,
            canonical_url=canonical_url,
            job_id=str(result.job_id),
            decision=result.decision.value,
            ioc_count=result.ioc_count,
            entity_count=result.entity_count,
            tag_count=result.tag_count,
            attack_count=result.attack_count,
            dispatched_to_stage4=result.dispatched_to_stage4,
            skip_reason=result.skip_reason,
        )
    finally:
        db.close()
