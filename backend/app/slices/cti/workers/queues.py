"""Queue names used by CTI workers."""

from app.core.config import settings

INGESTION_QUEUE = settings.cti_ingestion_queue
PROCESSING_QUEUE = settings.cti_processing_queue
ENRICHMENT_QUEUE = settings.cti_enrichment_queue
EMBEDDING_QUEUE = settings.cti_embedding_queue
