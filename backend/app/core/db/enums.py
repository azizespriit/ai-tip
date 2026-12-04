"""Shared PostgreSQL enum types for all vertical slices."""

from sqlalchemy import Enum

USER_ROLE_ENUM = Enum("admin", "analyst", "viewer", name="user_role")
ARCHITECTURE_STATUS_ENUM = Enum(
    "uploaded",
    "extracting",
    "analyzing",
    "embedding",
    "completed",
    "completed_partial",
    "failed",
    name="architecture_status",
)
ZONE_TYPE_ENUM = Enum("dmz", "internal", "cloud", "iot", "scada", "other", name="zone_type")
ASSET_CRITICALITY_ENUM = Enum("critical", "high", "medium", "low", name="asset_criticality")
SOURCE_TYPE_ENUM = Enum("rss", "api", "manual", name="source_type")
TRUST_LEVEL_ENUM = Enum("high", "medium", "low", name="trust_level")
ARTICLE_STATUS_ENUM = Enum(
    "raw",
    "cleaned",
    "extracted",
    "enriched",
    "embedded",
    "failed",
    "rejected",
    name="article_status",
)
IOC_TYPE_ENUM = Enum(
    "ipv4",
    "ipv6",
    "domain",
    "url",
    "md5",
    "sha1",
    "sha256",
    "cve",
    "email",
    "filename",
    name="ioc_type",
)
EXTRACTION_METHOD_ENUM = Enum("regex", "ner", "manual", name="extraction_method")
# THREAT_ENTITY_TYPE_ENUM removed — entity_type is now VARCHAR(50).
# Raw NER labels are stored directly via _NER_LABEL_MAP mapping.
SEVERITY_LABEL_ENUM = Enum("low", "medium", "high", "critical", name="severity_label")
TICKET_PROVIDER_ENUM = Enum("trello", name="ticket_provider")
TICKET_STATUS_ENUM = Enum(
    "open",
    "in_progress",
    "review",
    "resolved",
    "closed",
    "pending_sync",
    name="ticket_status",
)
INGESTION_JOB_TYPE_ENUM = Enum(
    "fetch",
    "clean",
    "extract",
    "enrich",
    "embed",
    "full_pipeline",
    name="ingestion_job_type",
)
INGESTION_JOB_STATUS_ENUM = Enum("pending", "running", "completed", "failed", name="ingestion_job_status")
LLM_GENERATION_TYPE_ENUM = Enum(
    "architecture_profile",
    "chatbot_answer",
    "threat_summary",
    "remediation",
    "ticket_draft",
    name="llm_generation_type",
)
LLM_GENERATION_STATUS_ENUM = Enum("success", "failed", "timeout", name="llm_generation_status")
CHAT_ROLE_ENUM = Enum("user", "assistant", name="chat_role")
CHAT_MESSAGE_STATUS_ENUM = Enum(
    "pending",
    "in_progress",
    "completed",
    "failed",
    name="chat_message_status",
)
