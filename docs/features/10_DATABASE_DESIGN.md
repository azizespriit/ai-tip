# Feature: Database Design

> **PostgreSQL 16** (relational) � **Qdrant** (vector search) � **Redis 7** (cache & MQ)  
> **Migrations:** Alembic 1.14.x � **ORM:** SQLAlchemy 2.0.x

---

## Table of Contents

1. [Overview](#1-overview)
2. [Storage Decision Matrix](#2-storage-decision-matrix)
3. [PostgreSQL Schema � 22+ Tables](#3-postgresql-schema--22-tables)
4. [Indexes](#4-indexes)
5. [Entity-Relationship Diagram](#5-entity-relationship-diagram)
6. [Qdrant Collections](#6-qdrant-collections)
7. [Redis Key Patterns](#7-redis-key-patterns)
8. [Alembic Migration Strategy](#8-alembic-migration-strategy)
9. [Data Lifecycle & Retention](#9-data-lifecycle--retention)
10. [Backup Strategy](#10-backup-strategy)

---

## 1. Overview

Unified data layer supporting the full AI-TIP platform. Three storage engines optimized for their use cases: PostgreSQL for relational/transactional data (22+ tables), Qdrant for vector similarity search (2 collection families), and Redis for ephemeral caching, rate limiting, and Celery task brokering.

---

## 2. Storage Decision Matrix

| Data                             | Store          | Rationale                                     |
| -------------------------------- | -------------- | --------------------------------------------- |
| Users, auth, roles               | **PostgreSQL** | Relational, ACID, JWTs reference user rows    |
| CTI articles, IOCs, CVEs         | **PostgreSQL** | Structured, queryable, joins for detail pages |
| Threat scores, matches           | **PostgreSQL** | Relational to articles + architecture         |
| Architecture profiles            | **PostgreSQL** | JSON profile, linked to users                 |
| Architecture chunks (embeddings) | **Qdrant**     | Semantic similarity search for RAG            |
| CTI article embeddings           | **Qdrant**     | Semantic similarity for scoring + chatbot     |
| Chat sessions, messages          | **PostgreSQL** | Persistent, relational to users               |
| Tickets                          | **PostgreSQL** | Relational, status tracking                   |
| Remediations                     | **PostgreSQL** | Persistent, editable by analysts              |
| Session cache, rate limits       | **Redis**      | Ephemeral, fast access, TTL                   |
| Remediation cache                | **Redis**      | 24h TTL, fast repeated access                 |
| Celery task queue                | **Redis**      | Message broker for background jobs            |

---

## 3. PostgreSQL Schema � 22+ Tables

### 3.1 Auth & Users

```sql
-- 1. users
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255) NOT NULL,
    role            VARCHAR(20)  NOT NULL DEFAULT 'viewer'
                    CHECK (role IN ('admin', 'analyst', 'viewer')),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. refresh_tokens
CREATE TABLE refresh_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  VARCHAR(255) NOT NULL UNIQUE,
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 3.2 Architecture

```sql
-- 3. architecture_documents
CREATE TABLE architecture_documents (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    original_filename   VARCHAR(255) NOT NULL,
    file_path           VARCHAR(512) NOT NULL,
    file_hash           VARCHAR(64) NOT NULL,
    file_size_bytes     INTEGER NOT NULL,
    mime_type           VARCHAR(100) NOT NULL,
    raw_text            TEXT,
    status              VARCHAR(20) NOT NULL DEFAULT 'uploaded'
                        CHECK (status IN ('uploaded', 'extracting', 'analyzing',
                                          'embedding', 'completed', 'failed')),
    error_message       TEXT,
    profile_confidence  FLOAT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id)  -- One architecture per user (latest replaces previous)
);

-- 4. architecture_profiles
CREATE TABLE architecture_profiles (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id     UUID NOT NULL REFERENCES architecture_documents(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    profile_json    JSONB NOT NULL,   -- Full ArchitectureProfile object
    version         INTEGER NOT NULL DEFAULT 1,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id)
);

-- 5. architecture_zones
CREATE TABLE architecture_zones (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id      UUID NOT NULL REFERENCES architecture_profiles(id) ON DELETE CASCADE,
    zone_name       VARCHAR(255) NOT NULL,
    zone_type       VARCHAR(50) NOT NULL
                    CHECK (zone_type IN ('dmz', 'internal', 'cloud', 'iot', 'scada', 'other')),
    description     TEXT
);

-- 6. architecture_assets
CREATE TABLE architecture_assets (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    zone_id         UUID NOT NULL REFERENCES architecture_zones(id) ON DELETE CASCADE,
    asset_name      VARCHAR(255) NOT NULL,
    asset_type      VARCHAR(50) NOT NULL,
    vendor          VARCHAR(255),
    product         VARCHAR(255),
    version         VARCHAR(100),
    cpe             VARCHAR(512),
    criticality     VARCHAR(20) NOT NULL DEFAULT 'medium'
                    CHECK (criticality IN ('critical', 'high', 'medium', 'low')),
    exposed_services TEXT[]  -- Array of service names
);

-- 7. architecture_chunks
CREATE TABLE architecture_chunks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id     UUID NOT NULL REFERENCES architecture_documents(id) ON DELETE CASCADE,
    chunk_index     INTEGER NOT NULL,
    chunk_text      TEXT NOT NULL,
    token_count     INTEGER NOT NULL,
    section_title   VARCHAR(255),
    page_number     INTEGER,
    qdrant_point_id VARCHAR(64),  -- Reference to Qdrant point
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 3.3 CTI Pipeline

```sql
-- 8. cti_sources
CREATE TABLE cti_sources (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL UNIQUE,
    source_type     VARCHAR(20) NOT NULL
                    CHECK (source_type IN ('rss', 'api', 'manual')),
    url             VARCHAR(1024) NOT NULL,
    trust_level     VARCHAR(10) NOT NULL DEFAULT 'medium'
                    CHECK (trust_level IN ('high', 'medium', 'low')),
    fetch_interval  INTEGER NOT NULL DEFAULT 3600,  -- seconds
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_fetched_at TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. cti_articles
CREATE TABLE cti_articles (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id       UUID NOT NULL REFERENCES cti_sources(id) ON DELETE CASCADE,
    title           VARCHAR(1024) NOT NULL,
    url             VARCHAR(2048) NOT NULL UNIQUE,
    content_hash    VARCHAR(64) NOT NULL UNIQUE,  -- SHA-256 of cleaned content
    raw_content     TEXT,
    cleaned_content TEXT,
    published_at    TIMESTAMPTZ,
    fetched_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status          VARCHAR(20) NOT NULL DEFAULT 'raw'
                    CHECK (status IN ('raw', 'cleaned', 'enriched', 'embedded', 'failed')),
    language        VARCHAR(10),
    word_count      INTEGER,
    qdrant_point_id VARCHAR(64),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 10. iocs
CREATE TABLE iocs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id          UUID NOT NULL REFERENCES cti_articles(id) ON DELETE CASCADE,
    ioc_type            VARCHAR(30) NOT NULL
                        CHECK (ioc_type IN ('ipv4', 'ipv6', 'domain', 'url', 'md5',
                                            'sha1', 'sha256', 'cve', 'email', 'filename')),
    value               TEXT NOT NULL,
    context             TEXT,
    extraction_method   VARCHAR(20) NOT NULL DEFAULT 'regex'
                        CHECK (extraction_method IN ('regex', 'ner', 'manual')),
    confidence          FLOAT,
    first_seen_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (article_id, ioc_type, value)
);

-- 11. threat_entities
CREATE TABLE threat_entities (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id      UUID NOT NULL REFERENCES cti_articles(id) ON DELETE CASCADE,
    entity_type     VARCHAR(30) NOT NULL
                    CHECK (entity_type IN ('malware', 'apt_group', 'tool', 'product', 'vendor')),
    value           VARCHAR(512) NOT NULL,
    confidence      FLOAT NOT NULL,
    extraction_model VARCHAR(50) NOT NULL DEFAULT 'securbert',
    UNIQUE (article_id, entity_type, value)
);

-- 12. cti_article_tags
CREATE TABLE cti_article_tags (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id      UUID NOT NULL REFERENCES cti_articles(id) ON DELETE CASCADE,
    label           VARCHAR(100) NOT NULL,
    score           FLOAT NOT NULL,
    classification_model VARCHAR(50) NOT NULL DEFAULT 'mdeberta-xnli',
    UNIQUE (article_id, label)
);

-- 13. cti_article_attack_techniques
CREATE TABLE cti_article_attack_techniques (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id      UUID NOT NULL REFERENCES cti_articles(id) ON DELETE CASCADE,
    technique_id    VARCHAR(20) NOT NULL,
    technique_name  VARCHAR(255),
    matched_keyword VARCHAR(255),
    UNIQUE (article_id, technique_id)
);

-- 14. cves
CREATE TABLE cves (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cve_id          VARCHAR(20) NOT NULL UNIQUE,
    description     TEXT,
    cvss_base_score FLOAT,
    cvss_severity   VARCHAR(10)
                    CHECK (cvss_severity IN ('none', 'low', 'medium', 'high', 'critical')),
    epss_score      FLOAT,
    epss_percentile FLOAT,
    in_kev          BOOLEAN NOT NULL DEFAULT FALSE,
    kev_date_added  DATE,
    nvd_last_modified TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 15. article_cves (many-to-many)
CREATE TABLE article_cves (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id  UUID NOT NULL REFERENCES cti_articles(id) ON DELETE CASCADE,
    cve_id      UUID NOT NULL REFERENCES cves(id) ON DELETE CASCADE,
    UNIQUE (article_id, cve_id)
);

-- 16. ingestion_jobs
CREATE TABLE ingestion_jobs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id       UUID REFERENCES cti_sources(id) ON DELETE SET NULL,
    job_type        VARCHAR(30) NOT NULL
                    CHECK (job_type IN ('fetch', 'clean', 'enrich', 'embed', 'full_pipeline')),
    status          VARCHAR(20) NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    articles_processed INTEGER NOT NULL DEFAULT 0,
    articles_failed    INTEGER NOT NULL DEFAULT 0,
    error_message   TEXT,
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 3.4 Scoring & Matching

```sql
-- 17. threat_scores
CREATE TABLE threat_scores (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id          UUID NOT NULL REFERENCES cti_articles(id) ON DELETE CASCADE,
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    relevance_score     FLOAT NOT NULL CHECK (relevance_score >= 0 AND relevance_score <= 100),
    risk_score          FLOAT NOT NULL CHECK (risk_score >= 0 AND risk_score <= 100),
    severity_label      VARCHAR(10) NOT NULL
                        CHECK (severity_label IN ('low', 'medium', 'high', 'critical')),
    score_explanation   TEXT,
    score_breakdown     JSONB NOT NULL,
    computed_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (article_id, user_id)
);

-- 18. architecture_matches
CREATE TABLE architecture_matches (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    score_id        UUID NOT NULL REFERENCES threat_scores(id) ON DELETE CASCADE,
    asset_id        UUID REFERENCES architecture_assets(id) ON DELETE SET NULL,
    zone_name       VARCHAR(255),
    asset_name      VARCHAR(255),
    match_type      VARCHAR(30) NOT NULL
                    CHECK (match_type IN ('product', 'vendor', 'technology', 'cpe', 'service')),
    confidence      FLOAT NOT NULL,
    matched_text    TEXT
);
```

### 3.5 Remediations & LLM Logging

```sql
-- 19. remediations
CREATE TABLE remediations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id      UUID NOT NULL REFERENCES cti_articles(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content         TEXT NOT NULL,
    confidence      FLOAT,
    is_edited       BOOLEAN NOT NULL DEFAULT FALSE,
    prompt_version  VARCHAR(20) NOT NULL,
    model_name      VARCHAR(100) NOT NULL,
    generated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (article_id, user_id)
);

-- 20. llm_generations (audit log for all LLM calls)
CREATE TABLE llm_generations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generation_type VARCHAR(30) NOT NULL
                    CHECK (generation_type IN ('architecture_profile', 'chatbot_answer',
                                                'remediation', 'ticket_draft')),
    model_name      VARCHAR(100) NOT NULL,
    prompt_version  VARCHAR(20),
    input_tokens    INTEGER,
    output_tokens   INTEGER,
    latency_ms      INTEGER,
    status          VARCHAR(20) NOT NULL DEFAULT 'success'
                    CHECK (status IN ('success', 'failed', 'timeout')),
    error_message   TEXT,
    user_id         UUID REFERENCES users(id) ON DELETE SET NULL,
    reference_id    UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 3.6 Chatbot

```sql
-- 21. chat_sessions
CREATE TABLE chat_sessions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           VARCHAR(255),
    message_count   INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 22. chat_messages
CREATE TABLE chat_messages (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id      UUID NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role            VARCHAR(10) NOT NULL CHECK (role IN ('user', 'assistant')),
    content         TEXT NOT NULL,
    sources_json    JSONB,
    token_count     INTEGER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 3.7 Tickets & Integrations

```sql
-- 23. tickets
CREATE TABLE tickets (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id      UUID NOT NULL REFERENCES cti_articles(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider        VARCHAR(20) NOT NULL DEFAULT 'trello'
                    CHECK (provider IN ('trello')),
    external_id     VARCHAR(255),
    external_url    VARCHAR(1024),
    title           VARCHAR(512) NOT NULL,
    description     TEXT,
    severity_label  VARCHAR(10) NOT NULL
                    CHECK (severity_label IN ('low', 'medium', 'high', 'critical')),
    status          VARCHAR(30) NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open', 'in_progress', 'review', 'resolved',
                                      'closed', 'pending_sync')),
    auto_created    BOOLEAN NOT NULL DEFAULT FALSE,
    due_at          TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (article_id, user_id, provider)
);

-- 24. integration_configs
CREATE TABLE integration_configs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider            VARCHAR(20) NOT NULL DEFAULT 'trello',
    encrypted_api_key   TEXT NOT NULL,
    encrypted_token     TEXT,
    board_id            VARCHAR(100),
    list_id             VARCHAR(100),
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    last_verified_at    TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, provider)
);
```

---

## 4. Indexes

```sql
-- Auth & Sessions
CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_expires ON refresh_tokens(expires_at) WHERE revoked = FALSE;

-- Architecture
CREATE INDEX idx_arch_documents_user_id ON architecture_documents(user_id);
CREATE INDEX idx_arch_profiles_user_id ON architecture_profiles(user_id);
CREATE INDEX idx_arch_zones_profile_id ON architecture_zones(profile_id);
CREATE INDEX idx_arch_assets_zone_id ON architecture_assets(zone_id);
CREATE INDEX idx_arch_chunks_document_id ON architecture_chunks(document_id);

-- CTI
CREATE INDEX idx_cti_articles_source_id ON cti_articles(source_id);
CREATE INDEX idx_cti_articles_published ON cti_articles(published_at DESC);
CREATE INDEX idx_cti_articles_status ON cti_articles(status);
CREATE INDEX idx_cti_articles_fetched ON cti_articles(fetched_at DESC);

-- IOCs & Entities
CREATE INDEX idx_iocs_article_id ON iocs(article_id);
CREATE INDEX idx_iocs_type ON iocs(ioc_type);
CREATE INDEX idx_iocs_value ON iocs(value);
CREATE INDEX idx_threat_entities_article ON threat_entities(article_id);
CREATE INDEX idx_article_tags_article ON cti_article_tags(article_id);
CREATE INDEX idx_article_attack_article ON cti_article_attack_techniques(article_id);

-- CVEs
CREATE INDEX idx_cves_in_kev ON cves(in_kev) WHERE in_kev = TRUE;
CREATE INDEX idx_article_cves_article ON article_cves(article_id);
CREATE INDEX idx_article_cves_cve ON article_cves(cve_id);

-- Scoring
CREATE INDEX idx_threat_scores_article_user ON threat_scores(article_id, user_id);
CREATE INDEX idx_threat_scores_severity ON threat_scores(severity_label);
CREATE INDEX idx_arch_matches_score ON architecture_matches(score_id);

-- Chat
CREATE INDEX idx_chat_sessions_user ON chat_sessions(user_id);
CREATE INDEX idx_chat_sessions_updated ON chat_sessions(updated_at DESC);
CREATE INDEX idx_chat_messages_session ON chat_messages(session_id);
CREATE INDEX idx_chat_messages_created ON chat_messages(created_at);

-- Tickets
CREATE INDEX idx_tickets_user ON tickets(user_id);
CREATE INDEX idx_tickets_article ON tickets(article_id);
CREATE INDEX idx_tickets_status ON tickets(status);

-- Remediations
CREATE INDEX idx_remediations_article_user ON remediations(article_id, user_id);

-- LLM Audit
CREATE INDEX idx_llm_generations_type ON llm_generations(generation_type);
CREATE INDEX idx_llm_generations_created ON llm_generations(created_at DESC);
CREATE INDEX idx_llm_generations_user ON llm_generations(user_id);

-- Ingestion Jobs
CREATE INDEX idx_ingestion_jobs_source ON ingestion_jobs(source_id);
CREATE INDEX idx_ingestion_jobs_status ON ingestion_jobs(status);
```

**Index Justification:**

| Index                              | Supports Query                                   |
| ---------------------------------- | ------------------------------------------------ |
| `idx_cti_articles_published`       | Dashboard: latest threats, sorted by date        |
| `idx_cti_articles_status`          | Pipeline: find articles at each processing stage |
| `idx_iocs_type` + `idx_iocs_value` | IOC Explorer: filter by type, search by value    |
| `idx_threat_scores_severity`       | Threat Radar: filter by severity                 |
| `idx_chat_sessions_updated`        | Chatbot sidebar: recent sessions first           |
| `idx_tickets_status`               | Ticket dashboard: filter by status               |
| `idx_cves_in_kev`                  | Scoring: fast KEV lookup (partial index)         |

---

## 5. Entity-Relationship Diagram

```
                    +--------------+
                    �    users     �
                    �--------------�
                    � id (PK)      �
                    � email        �
                    � role         �
                    +--------------+
                           �
          +----------------+-----------------------------------+
          �                �                �                  �
          ?                ?                ?                  ?
+-----------------+ +--------------+ +--------------+ +------------------+
� refresh_tokens  � � architecture � � chat_sessions� � integration      �
�                 � � _documents   � �              � � _configs         �
+-----------------+ +--------------+ +--------------+ +------------------+
                           �                �
                           ?                ?
                    +--------------+ +--------------+
                    � architecture � � chat_messages�
                    � _profiles    � +--------------+
                    +--------------+
                           �
                    +--------------+
                    ?              ?
             +------------+ +----------------+
             � arch_zones � � arch_chunks    �
             +------------+ +----------------+
                    �
                    ?
             +------------+
             � arch_assets�
             +------------+


+--------------+
� cti_sources  �
+--------------+
       �
       ?
+--------------+     +--------------+     +--------------+
� cti_articles �----?�    iocs      �     � threat_scores�
�              �----?�threat_entities�     � (per user)   �
�              �----?�cti_article   �     +--------------+
�              �     �  _tags       �            �
�              �----?�article_attack�            ?
�              �     � _techniques  �     +--------------+
�              �     +--------------+     � architecture �
�              �----?+--------------+     � _matches     �
�              �     � article_cves �     +--------------+
+--------------+     +--------------+
                            �
                            ?
                     +--------------+
                     �    cves      �
                     +--------------+

+--------------+     +--------------+     +--------------+
�   tickets    �     � remediations �     �llm_generations�
�(article+user)�     �(article+user)�     �  (audit log) �
+--------------+     +--------------+     +--------------+

+--------------+
�ingestion_jobs�
+--------------+
```

**Key Relationships:**

| Parent                 | Child                         | FK Column   | On Delete |
| ---------------------- | ----------------------------- | ----------- | --------- |
| users                  | refresh_tokens                | user_id     | CASCADE   |
| users                  | architecture_documents        | user_id     | CASCADE   |
| users                  | architecture_profiles         | user_id     | CASCADE   |
| users                  | chat_sessions                 | user_id     | CASCADE   |
| users                  | threat_scores                 | user_id     | CASCADE   |
| users                  | remediations                  | user_id     | CASCADE   |
| users                  | tickets                       | user_id     | CASCADE   |
| users                  | integration_configs           | user_id     | CASCADE   |
| architecture_documents | architecture_profiles         | document_id | CASCADE   |
| architecture_documents | architecture_chunks           | document_id | CASCADE   |
| architecture_profiles  | architecture_zones            | profile_id  | CASCADE   |
| architecture_zones     | architecture_assets           | zone_id     | CASCADE   |
| cti_sources            | cti_articles                  | source_id   | CASCADE   |
| cti_articles           | iocs                          | article_id  | CASCADE   |
| cti_articles           | threat_entities               | article_id  | CASCADE   |
| cti_articles           | cti_article_tags              | article_id  | CASCADE   |
| cti_articles           | cti_article_attack_techniques | article_id  | CASCADE   |
| cti_articles           | article_cves                  | article_id  | CASCADE   |
| cves                   | article_cves                  | cve_id      | CASCADE   |
| chat_sessions          | chat_messages                 | session_id  | CASCADE   |
| threat_scores          | architecture_matches          | score_id    | CASCADE   |
| cti_sources            | ingestion_jobs                | source_id   | SET NULL  |
| users                  | llm_generations               | user_id     | SET NULL  |

---

## 6. Qdrant Collections

### 6.1 Architecture Chunks Collection

```
Collection:  arch_{user_id}   (one per user)
Dimension:   1024              (BGE-M3)
Distance:    Cosine
```

**Point Payload Schema:**

```json
{
  "chunk_index": 3,
  "chunk_text": "The DMZ zone contains an NGINX reverse proxy...",
  "section_title": "Network Architecture",
  "page_number": 2,
  "document_id": "uuid",
  "token_count": 487
}
```

**Operations:**

- Created on architecture upload (after chunking + embedding)
- Deleted and recreated on architecture re-upload
- Queried by chatbot RAG pipeline (`top_k=20`)

### 6.2 CTI Articles Collection

```
Collection:  cti_articles
Dimension:   1024              (BGE-M3)
Distance:    Cosine
```

**Point Payload Schema:**

```json
{
  "article_id": "uuid",
  "title": "New Ransomware Targets Healthcare",
  "source_name": "BleepingComputer",
  "published_at": "2025-01-15T10:00:00Z",
  "tags": ["ransomware", "exploit"],
  "ioc_types": ["ipv4", "sha256", "cve"],
  "status": "embedded"
}
```

**Operations:**

- One point per article (embedded from cleaned_content)
- Queried for scoring (semantic similarity to architecture)
- Queried by chatbot for threat context retrieval

### 6.3 Collection Management

```python
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance

def ensure_collection(client: QdrantClient, name: str):
    """Create collection if it doesn't exist."""
    collections = [c.name for c in client.get_collections().collections]
    if name not in collections:
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(
                size=1024,
                distance=Distance.COSINE,
            ),
        )
```

---

## 7. Redis Key Patterns

### 7.1 Cache Keys

| Pattern                              | TTL | Purpose                                |
| ------------------------------------ | --- | -------------------------------------- |
| `remediation:{article_id}:{user_id}` | 24h | Cached remediation content             |
| `scores:{article_id}:{user_id}`      | 1h  | Cached threat scores                   |
| `architecture_status:{user_id}`      | 5m  | Architecture processing status         |
| `article_detail:{article_id}`        | 15m | Cached article detail (with IOCs/CVEs) |
| `cti_source:{source_id}:last_fetch`  | �   | Last fetch timestamp per source        |

### 7.2 Rate Limiting

| Pattern                      | TTL | Purpose                          |
| ---------------------------- | --- | -------------------------------- |
| `ratelimit:login:{ip}`       | 15m | Login attempts per IP (max 5)    |
| `ratelimit:api:{user_id}`    | 1m  | API calls per user (max 100/min) |
| `ratelimit:trello:{user_id}` | 1m  | Trello API calls (max 10/min)    |

### 7.3 Session & Misc

| Pattern                     | TTL | Purpose                             |
| --------------------------- | --- | ----------------------------------- |
| `circuit_breaker:{service}` | 5m  | Circuit breaker state (open/closed) |
| `kev_cache`                 | 6h  | Cached CISA KEV list                |

### 7.4 Celery Keys

| Pattern                  | Purpose             |
| ------------------------ | ------------------- |
| `celery` (default queue) | Task message broker |
| `celery-results:*`       | Task result backend |

---

## 8. Alembic Migration Strategy

### 8.1 Naming Convention

```python
# alembic/env.py
naming_convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
```

### 8.2 Migration Workflow

```bash
# Create new migration
alembic revision --autogenerate -m "add_iocs_last_seen_at"

# Apply all pending migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1

# Show current revision
alembic current
```

### 8.3 Rules

1. **Never edit a migration that has been applied** to shared environments
2. **One migration per logical change** (don't bundle unrelated changes)
3. **Always include `downgrade()`** with reverse operations
4. **Test both upgrade and downgrade** locally before committing
5. **Seed data** goes in a separate migration or seed script

### 8.4 Seed Data (Initial CTI Sources)

```sql
INSERT INTO cti_sources (id, name, source_type, url, trust_level, fetch_interval)
VALUES
  (gen_random_uuid(), 'CISA KEV', 'api',
   'https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json',
   'high', 21600),
  (gen_random_uuid(), 'The Hacker News', 'rss',
   'https://feeds.feedburner.com/TheHackersNews', 'medium', 3600),
  (gen_random_uuid(), 'BleepingComputer', 'rss',
   'https://www.bleepingcomputer.com/feed/', 'medium', 3600),
  (gen_random_uuid(), 'Krebs on Security', 'rss',
   'https://krebsonsecurity.com/feed/', 'high', 3600),
  (gen_random_uuid(), 'US-CERT Alerts', 'rss',
   'https://www.us-cert.gov/ncas/alerts.xml', 'high', 3600),
  (gen_random_uuid(), 'FIRST EPSS', 'api',
   'https://epss.cyentia.com/epss_scores-current.csv.gz', 'high', 86400);
```

---

## 9. Data Lifecycle & Retention

| Data               | Retention         | Cleanup                        |
| ------------------ | ----------------- | ------------------------------ |
| CTI articles       | Indefinite        | Manual archive (post-MVP)      |
| IOCs               | Indefinite        | Deduplicated on ingestion      |
| CVEs               | Indefinite        | Updated on re-fetch            |
| Threat scores      | Until recomputed  | Overwrite on recompute         |
| Remediations       | Until regenerated | Overwrite on regenerate        |
| Chat messages      | Indefinite        | User can delete sessions       |
| LLM generations    | 90 days           | Celery cleanup task (post-MVP) |
| Ingestion jobs     | 30 days           | Celery cleanup task (post-MVP) |
| Refresh tokens     | Until expired     | Cleanup expired tokens daily   |
| Qdrant arch chunks | Until re-upload   | Drop and recreate collection   |
| Redis cache        | Per-key TTL       | Auto-expiry                    |

---

## 10. Backup Strategy

### MVP (Local Dev)

- PostgreSQL: `pg_dump` on demand
- Qdrant: Docker volume backup
- Redis: No backup needed (ephemeral cache)

### Production (Post-MVP)

- PostgreSQL: Daily automated `pg_dump`, WAL archiving
- Qdrant: Snapshot API + volume backup
- Tested restore procedure documented

---

> **Related Feature Docs:**
>
> - [01_AUTHENTICATION.md](01_AUTHENTICATION.md) � users, refresh_tokens
> - [02_ARCHITECTURE_UPLOAD.md](02_ARCHITECTURE_UPLOAD.md) � architecture\_\* tables, Qdrant arch collection
> - [03_CHATBOT_RAG.md](03_CHATBOT_RAG.md) � chat_sessions, chat_messages, Qdrant queries
> - [04_CTI_PIPELINE.md](04_CTI_PIPELINE.md) � cti_sources, cti_articles, iocs, entities, tags, cves
> - [05_IOC_EXTRACTION.md](05_IOC_EXTRACTION.md) � iocs, threat_entities, cti_article_tags
> - [06_SCORING_ENGINE.md](06_SCORING_ENGINE.md) � threat_scores, architecture_matches
> - [07_REMEDIATION.md](07_REMEDIATION.md) � remediations, llm_generations
> - [08_TICKET_AUTOMATION.md](08_TICKET_AUTOMATION.md) � tickets, integration_configs

