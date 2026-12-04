# Schema By Feature

This schema is split by vertical slice ownership.
Definitions are implemented in app/slices/\*/models.py for Alembic autogenerate.

## auth

### users

- id UUID PK default gen_random_uuid()
- email VARCHAR(255) unique not null
- hashed_password VARCHAR(255) not null
- full_name VARCHAR(255) not null
- role user_role enum default viewer
- is_active BOOLEAN default true
- created_at TIMESTAMPTZ default now()
- updated_at TIMESTAMPTZ default now()

### refresh_tokens

- id UUID PK default gen_random_uuid()
- user_id UUID FK users.id cascade
- token_hash VARCHAR(255) unique not null
- expires_at TIMESTAMPTZ not null
- revoked BOOLEAN default false
- created_at TIMESTAMPTZ default now()

## architecture

### architecture_documents

- id UUID PK default gen_random_uuid()
- user_id UUID FK users.id cascade (unique one architecture per user)
- original_filename VARCHAR(255) not null
- file_path VARCHAR(512) not null
- file_hash VARCHAR(64) not null
- file_size_bytes INTEGER > 0
- mime_type VARCHAR(100) not null
- raw_text TEXT nullable
- status architecture_status enum default uploaded
- error_message TEXT nullable
- profile_confidence FLOAT nullable
- created_at TIMESTAMPTZ default now()
- updated_at TIMESTAMPTZ default now()

### architecture_profiles

- id UUID PK default gen_random_uuid()
- document_id UUID FK architecture_documents.id cascade
- user_id UUID FK users.id cascade (unique)
- profile_json JSONB not null
- version INTEGER >= 1 default 1
- created_at TIMESTAMPTZ default now()

### architecture_zones

- id UUID PK default gen_random_uuid()
- profile_id UUID FK architecture_profiles.id cascade
- zone_name VARCHAR(255) not null
- zone_type zone_type enum not null
- description TEXT nullable

### architecture_assets

- id UUID PK default gen_random_uuid()
- zone_id UUID FK architecture_zones.id cascade
- asset_name VARCHAR(255) not null
- asset_type VARCHAR(50) not null
- vendor VARCHAR(255) nullable
- product VARCHAR(255) nullable
- version VARCHAR(100) nullable
- cpe VARCHAR(512) nullable
- criticality asset_criticality enum default medium
- exposed_services TEXT[] nullable

### architecture_services

- id UUID PK default gen_random_uuid()
- asset_id UUID FK architecture_assets.id cascade
- service_name VARCHAR(255) not null
- protocol VARCHAR(20) nullable
- port INTEGER nullable in [1, 65535]
- is_exposed BOOLEAN default false
- created_at TIMESTAMPTZ default now()
- unique(asset_id, service_name, protocol, port)

### architecture_chunks

- id UUID PK default gen_random_uuid()
- document_id UUID FK architecture_documents.id cascade
- chunk_index INTEGER >= 0
- chunk_text TEXT not null
- token_count INTEGER > 0
- section_title VARCHAR(255) nullable
- page_number INTEGER nullable
- qdrant_point_id VARCHAR(64) nullable
- created_at TIMESTAMPTZ default now()
- unique(document_id, chunk_index)

## chatbot

### chat_sessions

- id UUID PK default gen_random_uuid()
- user_id UUID FK users.id cascade
- title VARCHAR(255) nullable
- message_count INTEGER >= 0 default 0
- created_at TIMESTAMPTZ default now()
- updated_at TIMESTAMPTZ default now()

### chat_messages

- id UUID PK default gen_random_uuid()
- session_id UUID FK chat_sessions.id cascade
- role chat_role enum not null
- content TEXT not null
- sources_json JSONB nullable
- token_count INTEGER nullable
- created_at TIMESTAMPTZ default now()

## cti

### cti_sources

- id UUID PK default gen_random_uuid()
- name VARCHAR(255) unique not null
- source_type source_type enum not null
- url VARCHAR(1024) not null
- trust_level trust_level enum default medium
- fetch_interval INTEGER > 0 default 3600
- is_active BOOLEAN default true
- last_fetched_at TIMESTAMPTZ nullable
- created_at TIMESTAMPTZ default now()
- updated_at TIMESTAMPTZ default now()

### cti_articles

- id UUID PK default gen_random_uuid()
- source_id UUID FK cti_sources.id cascade
- title VARCHAR(1024) not null
- url VARCHAR(2048) unique not null
- content_hash VARCHAR(64) unique not null
- raw_content TEXT nullable
- cleaned_content TEXT nullable
- published_at TIMESTAMPTZ nullable
- fetched_at TIMESTAMPTZ default now()
- status article_status enum default raw
- language VARCHAR(10) nullable
- word_count INTEGER nullable
- qdrant_point_id VARCHAR(64) nullable
- created_at TIMESTAMPTZ default now()
- updated_at TIMESTAMPTZ default now()

### threat_entities

- id UUID PK default gen_random_uuid()
- article_id UUID FK cti_articles.id cascade
- entity_type threat_entity_type enum not null
- value VARCHAR(512) not null
- confidence FLOAT not null
- extraction_model VARCHAR(50) default SecureBERT-2.0
- unique(article_id, entity_type, value)

### cti_article_tags

- id UUID PK default gen_random_uuid()
- article_id UUID FK cti_articles.id cascade
- label VARCHAR(100) not null
- score FLOAT not null
- classification_model VARCHAR(50) default mdeberta-xnli
- unique(article_id, label)

### cti_article_attack_techniques

- id UUID PK default gen_random_uuid()
- article_id UUID FK cti_articles.id cascade
- technique_id VARCHAR(20) not null
- technique_name VARCHAR(255) nullable
- matched_keyword VARCHAR(255) nullable
- unique(article_id, technique_id)

### cves

- id UUID PK default gen_random_uuid()
- cve_id VARCHAR(20) unique not null
- description TEXT nullable
- cvss_base_score FLOAT nullable
- cvss_severity severity_label enum nullable
- epss_score FLOAT nullable
- epss_percentile FLOAT nullable
- in_kev BOOLEAN default false
- kev_date_added DATE nullable
- nvd_last_modified TIMESTAMPTZ nullable
- created_at TIMESTAMPTZ default now()
- updated_at TIMESTAMPTZ default now()

### article_cves

- id UUID PK default gen_random_uuid()
- article_id UUID FK cti_articles.id cascade
- cve_id UUID FK cves.id cascade
- unique(article_id, cve_id)

### ingestion_jobs

- id UUID PK default gen_random_uuid()
- source_id UUID FK cti_sources.id set null
- job_type ingestion_job_type enum not null
- status ingestion_job_status enum default pending
- articles_processed INTEGER >= 0 default 0
- articles_failed INTEGER >= 0 default 0
- error_message TEXT nullable
- started_at TIMESTAMPTZ nullable
- completed_at TIMESTAMPTZ nullable
- created_at TIMESTAMPTZ default now()

## ioc

### iocs

- id UUID PK default gen_random_uuid()
- article_id UUID FK cti_articles.id cascade
- ioc_type ioc_type enum not null
- value TEXT not null
- context TEXT nullable
- extraction_method extraction_method enum default regex
- confidence FLOAT nullable
- first_seen_at TIMESTAMPTZ default now()
- last_seen_at TIMESTAMPTZ default now()
- unique(article_id, ioc_type, value)

## scoring

### threat_scores

- id UUID PK default gen_random_uuid()
- article_id UUID FK cti_articles.id cascade
- user_id UUID FK users.id cascade
- relevance_score FLOAT in [0, 100]
- risk_score FLOAT in [0, 100]
- severity_label severity_label enum not null
- score_explanation TEXT nullable
- score_breakdown JSONB not null
- computed_at TIMESTAMPTZ default now()
- unique(article_id, user_id)

### architecture_matches

- id UUID PK default gen_random_uuid()
- score_id UUID FK threat_scores.id cascade
- asset_id UUID FK architecture_assets.id set null
- zone_name VARCHAR(255) nullable
- asset_name VARCHAR(255) nullable
- match_type VARCHAR(30) in {product, vendor, technology, cpe, service}
- confidence FLOAT not null
- matched_text TEXT nullable

## remediation

### remediations

- id UUID PK default gen_random_uuid()
- article_id UUID FK cti_articles.id cascade
- user_id UUID FK users.id cascade
- content TEXT not null
- confidence FLOAT nullable
- is_edited BOOLEAN default false
- prompt_version VARCHAR(20) not null
- model_name VARCHAR(100) not null
- generated_at TIMESTAMPTZ default now()
- updated_at TIMESTAMPTZ default now()
- unique(article_id, user_id)

### llm_generations

- id UUID PK default gen_random_uuid()
- generation_type llm_generation_type enum not null
- model_name VARCHAR(100) not null
- prompt_version VARCHAR(20) nullable
- input_tokens INTEGER nullable
- output_tokens INTEGER nullable
- latency_ms INTEGER nullable
- status llm_generation_status enum default success
- error_message TEXT nullable
- user_id UUID FK users.id set null
- reference_id UUID nullable
- created_at TIMESTAMPTZ default now()

## tickets

### tickets

- id UUID PK default gen_random_uuid()
- article_id UUID FK cti_articles.id cascade
- user_id UUID FK users.id cascade
- provider ticket_provider enum default trello
- external_id VARCHAR(255) nullable
- external_url VARCHAR(1024) nullable
- title VARCHAR(512) not null
- description TEXT nullable
- severity_label severity_label enum not null
- status ticket_status enum default open
- auto_created BOOLEAN default false
- due_at TIMESTAMPTZ nullable
- synced_at TIMESTAMPTZ nullable
- created_at TIMESTAMPTZ default now()
- updated_at TIMESTAMPTZ default now()
- unique(article_id, user_id, provider)

### integration_configs

- id UUID PK default gen_random_uuid()
- user_id UUID FK users.id cascade
- provider ticket_provider enum default trello
- config_encrypted BYTEA not null
- is_active BOOLEAN default true
- last_verified_at TIMESTAMPTZ nullable
- created_at TIMESTAMPTZ default now()
- updated_at TIMESTAMPTZ default now()
- unique(user_id, provider)

### audit_logs

- id UUID PK default gen_random_uuid()
- user_id UUID FK users.id set null
- action VARCHAR(100) not null
- resource_type VARCHAR(100) not null
- resource_id UUID nullable
- details JSONB nullable
- request_id VARCHAR(64) nullable
- created_at TIMESTAMPTZ default now()
