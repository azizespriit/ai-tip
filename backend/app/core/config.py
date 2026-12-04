"""Application settings.

This file defines only configuration wiring, not business logic.
"""

from __future__ import annotations

import logging

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_boot_logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        protected_namespaces=("settings_",),
    )

    environment: str
    debug: bool
    log_level: str
    api_host: str
    api_port: int
    api_prefix: str

    postgres_host: str
    postgres_port: int
    postgres_user: str
    postgres_password: str
    postgres_db: str
    database_url: str

    redis_host: str
    redis_port: int
    redis_db: int
    redis_url: str

    qdrant_url: str
    ollama_base_url: str
    ollama_model: str
    ollama_timeout_seconds: int
    ollama_num_ctx: int = 4096
    release_after_inference: bool = False
    llm_temperature: float
    llm_embedding_model: str
    llm_reranker_model: str = "BAAI/bge-reranker-v2-m3"

    # --- HuggingFace model settings ---
    hf_ner_model_id: str = "cisco-ai/SecureBERT2.0-NER"
    hf_zeroshot_model_id: str = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
    hf_models_cache_dir: str | None = None
    hf_device: str = "auto"
    hf_torch_dtype: str = "float16"
    hf_batch_size: int = 8
    hf_trust_remote_code: bool = False

    ner_enabled: bool = True
    zeroshot_enabled: bool = True
    ner_score_threshold: float = 0.5
    ner_aggregation_strategy: str = "first"
    ner_max_text_chars: int = 10000
    ner_max_batch_items: int = 16

    zeroshot_score_threshold: float = 0.3
    zeroshot_multi_label: bool = True
    zeroshot_max_labels_returned: int = 3
    zeroshot_hypothesis_template: str = "This text is about {}."
    zeroshot_max_text_chars: int = 10000
    zeroshot_max_batch_items: int = 16

    model_warmup_on_startup: bool = False
    model_inference_timeout_seconds: int = 120
    enable_model_fallbacks: bool = True
    enable_deterministic_classifier_fallback: bool = True
    enable_deterministic_ner_fallback: bool = True

    chatbot_max_history_turns: int = 3
    chatbot_query_expansion_count: int = 2
    chatbot_dense_top_k: int = 30
    chatbot_lexical_top_k: int = 30
    chatbot_fusion_top_k: int = 20
    chatbot_rerank_top_k: int = 10
    chatbot_dense_score_threshold: float = 0.20
    chatbot_rerank_score_threshold: float = 0.15
    chatbot_weak_evidence_threshold: float = 0.25
    chatbot_grounding_min_score: float = 0.15
    chatbot_context_max_words: int = 1400
    chatbot_history_max_words: int = 300
    chatbot_question_max_words: int = 150
    chatbot_generation_max_tokens: int = 512
    chatbot_http_max_connections: int = 12
    chatbot_http_keepalive_connections: int = 8
    chatbot_request_retries: int = 2
    chatbot_request_retry_backoff_seconds: float = 0.4
    chatbot_generation_concurrency: int = 8
    chatbot_enable_startup_warmup: bool = False

    dramatiq_queue: str = "default"
    dramatiq_architecture_queue: str = "architecture"
    dramatiq_heartbeat_queue: str = "heartbeat"
    scoring_queue: str = "scoring"
    cti_ingestion_queue: str = "ingestion"
    cti_processing_queue: str = "processing"
    cti_enrichment_queue: str = "enrichment"
    cti_embedding_queue: str = "embedding"
    scoring_cache_ttl_seconds: int = 3600
    scoring_recalc_batch_size: int = 50
    cisa_kev_url: str | None = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
    epss_api_url: str | None = "https://api.first.org/data/v1/epss"
    nvd_api_url: str = "https://services.nvd.nist.gov/rest/json/cves/2.0"
    nvd_api_key: str | None = None
    cti_fetch_retry_max_attempts: int = 3
    cti_fetch_retry_base_seconds: float = 1.0
    cti_fetch_retry_max_seconds: float = 8.0
    cti_circuit_failure_threshold: int = 3
    cti_circuit_open_seconds: int = 300
    cti_source_lock_seconds: int = 900
    cti_item_lock_seconds: int = 300
    cti_fetch_connect_timeout_seconds: int = 5
    cti_fetch_read_timeout_seconds: int = 20
    cti_fetch_cloudscraper_enabled: bool = True
    cti_fetch_rate_limit_rps: float = 2.0
    cti_fetch_rate_limit_burst: int = 5
    cti_fetch_rate_limit_wait_seconds: float = 30.0
    cti_enrich_rate_limit_rps: float = 5.0
    cti_enrich_rate_limit_burst: int = 10
    cti_enrich_rate_limit_wait_seconds: float = 30.0
    cti_schedule_rss_minutes: int = 60

    # --- Stage 1 thresholds ---
    cti_rss_min_summary_words: int = 20
    cti_page_min_editorial_words: int = 80

    # --- Stage 2 quality scoring thresholds ---
    cti_quality_min_usable_words: int = 100
    cti_quality_min_usable_paragraphs: int = 3
    cti_quality_min_degraded_words: int = 50
    cti_quality_min_rss_degraded_words: int = 15
    cti_quality_boilerplate_keyword_threshold: int = 2
    cti_quality_weight_word_count: float = 0.20
    cti_quality_weight_paragraph_count: float = 0.15
    cti_quality_weight_cti_density: float = 0.35
    cti_quality_weight_truncation: float = 0.15
    cti_quality_weight_boilerplate: float = 0.15
    cti_quality_usable_threshold: float = 0.50
    cti_quality_degraded_threshold: float = 0.25
    cti_extractor_min_words: int = 80

    # --- Stage 2 language detection ---
    cti_language_supported: str = "en"
    cti_language_min_confidence: float = 0.7

    @property
    def cti_supported_languages(self) -> list[str]:
        return [lang.strip() for lang in self.cti_language_supported.split(",") if lang.strip()]
    cti_schedule_kev_minutes: int = 360
    cti_schedule_epss_hour_utc: int = 2
    cti_kev_local_stale_minutes: int = 360
    cti_stage3_securebert_confidence_threshold: float = 0.7
    cti_stage3_securebert_review_threshold: float = 0.85
    cti_stage3_classifier_confidence_threshold: float = 0.5
    cti_stage3_classifier_top_k: int = 3
    cti_stage3_ioc_context_window: int = 100
    cti_stage3_ioc_whitelist_domains: str = "google.com,microsoft.com,github.com,example.com,localhost"
    cti_stage3_ioc_whitelist_ips: str = "127.0.0.1,0.0.0.0,8.8.8.8,8.8.4.4,1.1.1.1"
    cti_stage3_ioc_whitelist_email_domains: str = "example.com,test.com"

    # --- Stage 3 — SecureBERT entity extraction ---
    cti_stage3_securebert_model: str = "cisco-ai/SecureBERT2.0-NER"
    cti_stage3_securebert_max_chunk_tokens: int = 450
    cti_stage3_securebert_overlap_tokens: int = 50
    cti_stage3_securebert_batch_size: int = 8
    cti_stage3_securebert_timeout_seconds: int = 120
    cti_stage3_warmup_wait_seconds: int = 300
    cti_stage3_device: str = "cpu"

    # --- Stage 3 — mDeBERTa article classification ---
    cti_stage3_classifier_model: str = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
    cti_stage3_classifier_hypothesis_template: str = "This cybersecurity article is about {}."
    cti_stage3_classifier_multi_label: bool = True
    cti_stage3_classifier_max_input_length: int = 8000
    cti_stage3_classifier_timeout_seconds: int = 60

    # --- Stage 3 — ATTACK-BERT ATT&CK semantic mapping ---
    cti_stage3_attack_bert_model: str = "jackaduma/SecBERT"
    cti_stage3_attack_corpus_path: str = "data/attack_techniques.json"
    cti_stage3_attack_top_k_retrieval: int = 5
    cti_stage3_attack_min_semantic_confidence: float = 0.45
    cti_stage3_attack_embedding_batch_size: int = 32
    cti_stage3_attack_keyword_evidence_window: int = 120
    cti_stage3_attack_min_keyword_confidence: float = 0.30

    # --- Stage 5 — Embedding / Indexing ---
    cti_stage5_embedding_max_chars: int = 6000
    cti_stage5_embedding_text_version: str = "v1"
    cti_stage5_qdrant_collection: str = "cti_articles"
    cti_stage5_expected_vector_dimension: int = 1024
    cti_stage5_auto_create_collection: bool = True
    cti_stage5_retry_max_attempts: int = 3
    cti_stage5_retry_base_seconds: float = 1.0
    cti_stage5_retry_max_seconds: float = 8.0
    cti_stage5_embedding_timeout_seconds: int = 60

    jwt_secret_key: str
    jwt_algorithm: str
    jwt_access_token_expire_minutes: int
    jwt_refresh_token_expire_days: int
    bcrypt_cost: int

    auth_refresh_cookie_name: str
    auth_csrf_cookie_name: str
    csrf_header_name: str
    cookie_domain: str | None
    cookie_samesite: str
    cookie_secure: bool
    cookie_path: str

    login_rate_limit_attempts: int
    login_rate_limit_window_seconds: int
    account_lockout_attempts: int
    account_lockout_seconds: int

    # --- SMTP Email Notifications ---
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_use_tls: bool = True
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_from_name: str = "AITIP Threat Intelligence"
    smtp_enabled: bool = False

    cors_allow_origins: str
    cors_allow_credentials: bool

    upload_dir: str
    max_upload_size_mb: int
    allowed_upload_mimes: str

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]

    @property
    def allowed_upload_mime_list(self) -> list[str]:
        return [mime.strip() for mime in self.allowed_upload_mimes.split(",") if mime.strip()]

    @property
    def cti_stage3_whitelist_domains(self) -> set[str]:
        return {
            value.strip().lower()
            for value in self.cti_stage3_ioc_whitelist_domains.split(",")
            if value.strip()
        }

    @property
    def ioc_whitelist_domain_set(self) -> set[str]:
        return self.cti_stage3_whitelist_domains

    @property
    def cti_stage3_whitelist_ips(self) -> set[str]:
        return {
            value.strip()
            for value in self.cti_stage3_ioc_whitelist_ips.split(",")
            if value.strip()
        }

    @property
    def ioc_whitelist_ip_set(self) -> set[str]:
        return self.cti_stage3_whitelist_ips

    @property
    def cti_stage3_whitelist_email_domains_set(self) -> set[str]:
        return {
            value.strip().lower()
            for value in self.cti_stage3_ioc_whitelist_email_domains.split(",")
            if value.strip()
        }

    @property
    def ioc_whitelist_email_domain_set(self) -> set[str]:
        return self.cti_stage3_whitelist_email_domains_set

    @field_validator("cookie_domain", mode="before")
    @classmethod
    def _normalize_cookie_domain(cls, value: str | None) -> str | None:
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @field_validator("hf_models_cache_dir", mode="before")
    @classmethod
    def _normalize_cache_dir(cls, value: str | None) -> str | None:
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @model_validator(mode="after")
    def _validate_hf_models(self) -> "Settings":
        if self.ner_enabled and not (self.hf_ner_model_id or "").strip():
            raise ValueError(
                "NER_ENABLED is true but HF_NER_MODEL_ID is empty. "
                "Set a valid model ID or disable NER with NER_ENABLED=false."
            )
        if self.zeroshot_enabled and not (self.hf_zeroshot_model_id or "").strip():
            raise ValueError(
                "ZEROSHOT_ENABLED is true but HF_ZEROSHOT_MODEL_ID is empty. "
                "Set a valid model ID or disable zero-shot with ZEROSHOT_ENABLED=false."
            )
        if self.ner_enabled:
            _boot_logger.info("HF NER model configured: %s", self.hf_ner_model_id)
        if self.zeroshot_enabled:
            _boot_logger.info("HF zero-shot model configured: %s", self.hf_zeroshot_model_id)
        _boot_logger.info("HF device=%s  dtype=%s", self.hf_device, self.hf_torch_dtype)
        return self


settings = Settings()
