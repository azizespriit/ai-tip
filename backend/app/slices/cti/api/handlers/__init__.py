"""Handler exports."""

from app.slices.cti.api.handlers.article_query_handler import get_article_detail, get_article_summary, list_articles
from app.slices.cti.api.handlers.ingest_handler import trigger_ingestion
from app.slices.cti.api.handlers.job_handler import list_jobs
from app.slices.cti.api.handlers.source_handler import create_source, delete_source, list_sources, update_source

__all__ = [
    "create_source",
    "delete_source",
    "get_article_detail",
    "get_article_summary",
    "list_articles",
    "list_jobs",
    "list_sources",
    "trigger_ingestion",
    "update_source",
]
