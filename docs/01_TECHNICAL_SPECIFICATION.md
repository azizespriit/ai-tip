# AI-TIP — Technical Specification

> **Version:** 1.0 — Consolidated & Authoritative  
> **Status:** Supersedes all documents in `shared-docs/` and `docs/`  
> **LLM:** Qwen3-4B-Instruct via Ollama  
> **Last Updated:** 2026-03-17

---

## Table of Contents

1. [System Architecture Overview](#1-system-architecture-overview)
2. [Feature Matrix](#2-feature-matrix)
3. [Feature Summaries](#3-feature-summaries)
4. [API Endpoint Registry](#4-api-endpoint-registry)
5. [Data Architecture](#5-data-architecture)
6. [AI/ML Pipeline Summary](#6-aiml-pipeline-summary)
7. [External Integrations](#7-external-integrations)
8. [Non-Functional Requirements](#8-non-functional-requirements)
9. [Security Architecture](#9-security-architecture)
10. [Cross-Cutting Concerns](#10-cross-cutting-concerns)
11. [Resolved Design Decisions](#11-resolved-design-decisions)

---

## 1. System Architecture Overview

### 1.1 Layered Architecture

```
┌─────────────────────────────────────────────────────┐
│              PRESENTATION LAYER                      │
│   Next.js 16 · TypeScript · Tailwind · shadcn/ui    │
│   React Query (server) · Zustand (client auth)      │
└───────────────────────┬─────────────────────────────┘
                        │ REST + SSE
┌───────────────────────▼─────────────────────────────┐
│              APPLICATION LAYER                        │
│   FastAPI 0.115 · Pydantic v2 · SQLAlchemy 2.0      │
│   8 domain modules · JWT/RBAC middleware             │
│                                                       │
│  Auth │ Architecture │ Chatbot │ CTI │ IOC           │
│  Scoring │ Remediation │ Tickets │ Dashboard         │
└───────────────────────┬─────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────┐
│              WORKER LAYER (Dramatiq + Redis)            │
│   CTI Ingestion │ Arch Parsing │ Embedding           │
│   LLM Generation │ Scoring │ Ticket Sync            │
└──────┬─────────────┬───────────────┬────────────────┘
       │             │               │
┌──────▼──────┐ ┌────▼─────┐ ┌──────▼──────┐ ┌────────────┐
│ PostgreSQL  │ │ Qdrant   │ │ Redis       │ │ Ollama     │
│ 16          │ │ (vector) │ │ 7 (cache)   │ │ Qwen3-4B │
│ 22+ tables  │ │ 2 colls  │ │ MQ + cache  │ │ :11434     │
└─────────────┘ └──────────┘ └─────────────┘ └────────────┘
       │
┌──────▼─────────────────────────────────────────────┐
│           EXTERNAL SERVICES                         │
│ CISA KEV · FIRST EPSS · NVD API · RSS · Trello     │
└────────────────────────────────────────────────────┘
```

### 1.2 Data Flow Summary

```
External Feeds ──► CTI Workers ──► PostgreSQL (normalized articles)
                                      │
                                      ├──► IOC Extraction (regex + NER)
                                      ├──► Classification (mDeBERTa zero-shot)
                                      ├──► CVE Enrichment (NVD + EPSS + KEV)
                                      └──► Embedding (BGE-M3) ──► Qdrant

User Upload ──► Arch Worker ──► Text Extraction ──► LLM Profile (Qwen3-4B)
                                    │
                                    └──► Chunking ──► BGE-M3 ──► Qdrant

User Query ──► Chatbot ──► BGE-M3 Embed ──► Qdrant Search ──► Reranker ──► Qwen3-4B ──► SSE Stream

Analyst Views Article ──► Scoring Engine (Python) ──► Remediation (Qwen3-4B, cached)
                               │
                               └──► HIGH/CRITICAL ──► Ticket Worker ──► Trello
```

---

## 2. Feature Matrix

| #   | Feature                | Module       | Priority | LLM?     | Dependencies                                       |
| --- | ---------------------- | ------------ | -------- | -------- | -------------------------------------------------- |
| 1   | Authentication & RBAC  | auth         | P0       | No       | PostgreSQL, Redis, bcrypt                          |
| 2   | Architecture Upload    | architecture | P0       | Yes (4B) | PostgreSQL, Qdrant, Ollama, Dramatiq               |
| 3   | RAG Chatbot            | chatbot      | P0       | Yes (4B) | Qdrant, Ollama, Redis, PostgreSQL                  |
| 4   | CTI Ingestion Pipeline | cti          | P0       | No       | PostgreSQL, Qdrant, Redis, Dramatiq, External APIs |
| 5   | IOC Extraction         | ioc/cti      | P0       | No       | Regex engine, SecureBERT 2.0, PostgreSQL               |
| 6   | Scoring Engine         | scoring      | P0       | No       | PostgreSQL (pure Python)                           |
| 7   | Remediation            | remediation  | P1       | Yes (4B) | Ollama, Redis (cache), PostgreSQL                  |
| 8   | Ticket Automation      | tickets      | P1       | Yes (4B) | Trello API, PostgreSQL, Dramatiq                   |
| 9   | Dashboard UI           | frontend     | P0       | No       | All API endpoints                                  |
| 10  | Database Design        | core         | P0       | No       | PostgreSQL, Qdrant, Redis                          |

---

## 3. Feature Summaries

> Each feature has a dedicated deep-dive document in `features/`. Below is a concise overview.

### 3.1 Authentication & RBAC

→ [features/01_AUTHENTICATION.md](./features/01_AUTHENTICATION.md)

JWT-based authentication (HS256, 15-min access tokens, 7-day refresh tokens). Bcrypt password hashing (cost 12). Three roles (Admin/Analyst/Viewer) enforced on every endpoint. Redis-backed login rate limiting (5 attempts/15 min per IP) and account lockout (5 failures → 900s). HttpOnly refresh cookies with CSRF double-submit protection.

### 3.2 Architecture Upload & Profiling

→ [features/02_ARCHITECTURE_UPLOAD.md](./features/02_ARCHITECTURE_UPLOAD.md)

Upload PDF/DOCX/TXT architecture documents (max 20 MB, magic-byte validated). Dramatiq actor chain: text extraction → Qwen3-4B-Instruct profile extraction (zones, assets, services as structured JSON) → semantic chunking (512 tokens, 64 overlap) → BGE-M3 embedding → Qdrant upsert. One architecture per user (latest replaces previous). 5 LLM retries with regex fallback JSON parser for the 4B model.

### 3.3 RAG Chatbot

→ [features/03_CHATBOT_RAG.md](./features/03_CHATBOT_RAG.md)

LangGraph state machine orchestrating multi-turn RAG. Pipeline: BGE-M3 query embedding → Qdrant top-20 (threshold ≥0.3) → BGE Reranker top-5 (threshold ≥0.2) → Qwen3-4B generation. SSE streaming for token-by-token delivery. 3-turn history window. ~4000 token budget. Source attribution with chunk references. Graceful fallback if no relevant chunks found.

### 3.4 CTI Ingestion Pipeline

→ [features/04_CTI_PIPELINE.md](./features/04_CTI_PIPELINE.md)

5-stage Dramatiq pipeline: (1) Raw fetch from RSS/APIs, (2) HTML cleaning and normalization, (3) IOC extraction + NER + classification, (4) CVE enrichment via NVD/EPSS/KEV, (5) BGE-M3 embedding → Qdrant. 3-layer deduplication (URL unique, content SHA-256 hash, fuzzy title). Circuit breakers with exponential backoff for external APIs. Per-source trust levels (high/medium/low).

### 3.5 IOC Extraction

→ [features/05_IOC_EXTRACTION.md](./features/05_IOC_EXTRACTION.md)

Regex-first extraction for 10 IOC types (IPv4, IPv6, domain, URL, MD5, SHA1, SHA256, CVE, email, filename). SecureBERT 2.0 NER enhancement for cyber entities (malware, APT groups, tools, products, vendors). False-positive filtering (private IPs, benign domains). Confidence thresholds: regex = 1.0, SecureBERT 2.0 ≥ 0.7, mDeBERTa ≥ 0.5. No LLM involvement.

### 3.6 Scoring Engine

→ [features/06_SCORING_ENGINE.md](./features/06_SCORING_ENGINE.md)

Deterministic, pure Python — no LLM. **Relevance Score** (0–100): product match (25) + service match (15) + zone match (15) + ATT&CK TTP match (10) + semantic similarity (15) + critical asset match (20). **Risk Score** (0–100): KEV listed (25) + EPSS high (20) + source trust (15) + active exploitation (15) + IOC richness (10) + asset criticality (15). Severity: 0–39 LOW, 40–69 MEDIUM, 70–84 HIGH, 85–100 CRITICAL. Template-based explanations.

### 3.7 Remediation

→ [features/07_REMEDIATION.md](./features/07_REMEDIATION.md)

Qwen3-4B-Instruct generates architecture-specific remediation guidance from structured evidence (scores, IOCs, CVEs, matched assets, ATT&CK techniques). References NIST SP 800-53, CIS Controls v8, and MITRE mitigations. Output: 4 sections (Executive Summary, Immediate Actions, Medium-Term, Detection & References). Cached 24h in Redis + permanent in PostgreSQL. Confidence scoring (base 0.4, penalize generic advice, reward specific control IDs).

### 3.8 Ticket Automation

→ [features/08_TICKET_AUTOMATION.md](./features/08_TICKET_AUTOMATION.md)

Auto-creates Trello cards for HIGH (72h due) and CRITICAL (24h due) threats. Idempotent creation (UNIQUE constraint on article + user + provider). Fernet-encrypted API keys at rest. Qwen3-4B generates concise ticket descriptions. Periodic status sync from Trello (every 15 min). Color-coded labels (RED critical, ORANGE high, YELLOW medium, GREEN low).

### 3.9 Dashboard UI

→ [features/09_DASHBOARD_UI.md](./features/09_DASHBOARD_UI.md)

Next.js 16 + TypeScript + Tailwind CSS 4 + shadcn/ui. Dark cybersecurity theme (slate-900, indigo-500 accent). Pages: Dashboard (stats), Chatbot (SSE streaming), Threat Radar (paginated, filterable), IOC Explorer (searchable table), Tickets (status tracking), Settings (feeds, architecture, integrations). React Query for server state, Zustand for auth/architecture client state. Responsive (mobile/tablet/desktop).

### 3.10 Database Design

→ [features/10_DATABASE_DESIGN.md](./features/10_DATABASE_DESIGN.md)

PostgreSQL 16 with 22+ tables across 8 modules. Qdrant with 2 vector collections (architecture chunks per user, CTI articles shared). Redis for caching (24h TTL), rate limiting, Dramatiq broker, circuit breakers. Alembic migrations with named/versioned format. Comprehensive indexing strategy and data retention policies.

---

## 4. API Endpoint Registry

### 4.1 Authentication

| Method | Path                    | Auth   | Description                                  |
| ------ | ----------------------- | ------ | -------------------------------------------- |
| POST   | `/api/v1/auth/register` | Public | Create user account                          |
| POST   | `/api/v1/auth/login`    | Public | Login, returns access token + refresh cookie |
| POST   | `/api/v1/auth/refresh`  | Cookie | Rotate tokens via cookie + CSRF header       |
| POST   | `/api/v1/auth/logout`   | Bearer | Revoke refresh token                         |
| GET    | `/api/v1/auth/me`       | Bearer | Get current user profile                     |

### 4.2 Architecture

| Method | Path                                   | Auth     | Description                        |
| ------ | -------------------------------------- | -------- | ---------------------------------- |
| POST   | `/api/v1/architecture/upload`          | Analyst+ | Upload architecture document       |
| GET    | `/api/v1/architecture/status/{doc_id}` | Analyst+ | Check processing status            |
| GET    | `/api/v1/architecture/profile`         | Analyst+ | Get extracted architecture profile |
| DELETE | `/api/v1/architecture`                 | Analyst+ | Delete architecture and re-upload  |

### 4.3 Chatbot

| Method | Path                                  | Auth     | Description                        |
| ------ | ------------------------------------- | -------- | ---------------------------------- |
| POST   | `/api/v1/chat/sessions`               | Analyst+ | Create new chat session            |
| GET    | `/api/v1/chat/sessions`               | Analyst+ | List user's chat sessions          |
| POST   | `/api/v1/chat/sessions/{id}/messages` | Analyst+ | Send message (SSE stream response) |
| GET    | `/api/v1/chat/sessions/{id}/messages` | Analyst+ | Get conversation history           |
| DELETE | `/api/v1/chat/sessions/{id}`          | Analyst+ | Delete chat session                |

### 4.4 CTI & Threats

| Method | Path                        | Auth    | Description                           |
| ------ | --------------------------- | ------- | ------------------------------------- |
| GET    | `/api/v1/cti/articles`      | Viewer+ | List articles (paginated, filterable) |
| GET    | `/api/v1/cti/articles/{id}` | Viewer+ | Get article detail                    |
| POST   | `/api/v1/cti/ingest`        | Admin   | Trigger manual ingestion              |
| GET    | `/api/v1/cti/sources`       | Admin   | List configured CTI sources           |
| POST   | `/api/v1/cti/sources`       | Admin   | Add CTI source                        |
| PATCH  | `/api/v1/cti/sources/{id}`  | Admin   | Update CTI source                     |
| DELETE | `/api/v1/cti/sources/{id}`  | Admin   | Delete CTI source                     |

### 4.5 IOC

| Method | Path                 | Auth    | Description                 |
| ------ | -------------------- | ------- | --------------------------- |
| GET    | `/api/v1/iocs`       | Viewer+ | Search/filter IOCs          |
| GET    | `/api/v1/iocs/{id}`  | Viewer+ | Get IOC detail              |
| GET    | `/api/v1/iocs/stats` | Viewer+ | IOC type distribution stats |

### 4.6 Scoring

| Method | Path                               | Auth     | Description                    |
| ------ | ---------------------------------- | -------- | ------------------------------ |
| GET    | `/api/v1/scoring/article/{id}`     | Analyst+ | Get/compute scores for article |
| GET    | `/api/v1/scoring/batch`            | Analyst+ | Batch score multiple articles  |
| GET    | `/api/v1/scoring/explanation/{id}` | Analyst+ | Get score explanation          |

### 4.7 Remediation

| Method | Path                                           | Auth     | Description               |
| ------ | ---------------------------------------------- | -------- | ------------------------- |
| GET    | `/api/v1/remediations/article/{id}`            | Analyst+ | Get/generate remediation  |
| PUT    | `/api/v1/remediations/{id}`                    | Analyst+ | Edit remediation manually |
| POST   | `/api/v1/remediations/article/{id}/regenerate` | Analyst+ | Force regenerate          |

### 4.8 Tickets

| Method | Path                   | Auth     | Description                         |
| ------ | ---------------------- | -------- | ----------------------------------- |
| GET    | `/api/v1/tickets`      | Analyst+ | List tickets (filterable by status) |
| POST   | `/api/v1/tickets`      | Analyst+ | Create ticket manually              |
| GET    | `/api/v1/tickets/{id}` | Analyst+ | Get ticket detail                   |
| PATCH  | `/api/v1/tickets/{id}` | Analyst+ | Update ticket status                |
| DELETE | `/api/v1/tickets/{id}` | Admin    | Delete ticket                       |
| POST   | `/api/v1/tickets/sync` | Admin    | Force Trello sync                   |

### 4.9 Dashboard & Settings

| Method | Path                                      | Auth    | Description             |
| ------ | ----------------------------------------- | ------- | ----------------------- |
| GET    | `/api/v1/dashboard/stats`                 | Viewer+ | Overview statistics     |
| GET    | `/api/v1/dashboard/severity-distribution` | Viewer+ | Severity breakdown      |
| GET    | `/api/v1/dashboard/recent-threats`        | Viewer+ | Latest scored threats   |
| GET    | `/api/v1/settings/integrations`           | Admin   | Get integration configs |
| PUT    | `/api/v1/settings/integrations/trello`    | Admin   | Update Trello config    |
| GET    | `/api/v1/settings/users`                  | Admin   | List all users          |
| PATCH  | `/api/v1/settings/users/{id}`             | Admin   | Update user role/status |

### 4.10 Health

| Method | Path            | Auth   | Description                     |
| ------ | --------------- | ------ | ------------------------------- |
| GET    | `/health`       | Public | Basic health check              |
| GET    | `/health/ready` | Public | Readiness (DB + Redis + Qdrant) |

---

## 5. Data Architecture

### 5.1 PostgreSQL — 22+ Tables

| #   | Table                           | Module       | Purpose                                |
| --- | ------------------------------- | ------------ | -------------------------------------- |
| 1   | `users`                         | auth         | User accounts, roles                   |
| 2   | `refresh_tokens`                | auth         | JWT refresh token store                |
| 3   | `architecture_documents`        | architecture | Uploaded docs, processing status       |
| 4   | `architecture_profiles`         | architecture | JSONB structured profile               |
| 5   | `architecture_zones`            | architecture | DMZ, LAN, SOC zones                    |
| 6   | `architecture_assets`           | architecture | Servers, firewalls, services           |
| 7   | `architecture_services`         | architecture | Ports, protocols per asset             |
| 8   | `architecture_chunks`           | architecture | Document chunks for embedding tracking |
| 9   | `cti_sources`                   | cti          | Feed configurations                    |
| 10  | `cti_articles`                  | cti          | Raw + cleaned CTI content              |
| 11  | `cti_article_tags`              | cti          | Zero-shot classification labels        |
| 12  | `cti_article_attack_techniques` | cti          | MITRE ATT&CK mappings                  |
| 13  | `iocs`                          | ioc/cti      | Extracted IOC values                   |
| 14  | `threat_entities`               | cti          | NER-extracted entities                 |
| 15  | `cves`                          | cti          | CVE details + CVSS + EPSS              |
| 16  | `article_cves`                  | cti          | Article ↔ CVE junction                 |
| 17  | `threat_scores`                 | scoring      | Relevance + risk scores per user       |
| 18  | `architecture_matches`          | scoring      | Article ↔ asset match details          |
| 19  | `remediations`                  | remediation  | LLM-generated guidance                 |
| 20  | `tickets`                       | tickets      | Trello ticket records                  |
| 21  | `integration_configs`           | settings     | Encrypted API keys                     |
| 22  | `ingestion_jobs`                | cti          | Background job tracking                |
| 23  | `llm_generations`               | core         | LLM call audit trail                   |
| 24  | `audit_logs`                    | core         | User action audit                      |
| 25  | `chat_sessions`                 | chatbot      | Conversation sessions                  |
| 26  | `chat_messages`                 | chatbot      | Individual messages                    |

### 5.2 Qdrant Vector Collections

| Collection          | Naming           | Dimensions    | Distance | Payload Fields                                           |
| ------------------- | ---------------- | ------------- | -------- | -------------------------------------------------------- |
| Architecture chunks | `arch_{user_id}` | 1024 (BGE-M3) | Cosine   | text, chunk_idx, section, page, zone, asset, document_id |
| CTI articles        | `cti_articles`   | 1024 (BGE-M3) | Cosine   | article_id, title, source, published_at, category        |

### 5.3 Redis Key Patterns

| Pattern                                    | Type          | TTL  | Purpose                      |
| ------------------------------------------ | ------------- | ---- | ---------------------------- |
| `cache:summary:{article_id}`               | String (JSON) | 24h  | Cached threat summary        |
| `cache:remediation:{article_id}:{user_id}` | String (JSON) | 24h  | Cached remediation           |
| `cache:scores:{article_id}:{user_id}`      | String (JSON) | 1h   | Cached scores                |
| `ratelimit:login:{ip}`                     | Counter       | 15m  | Login rate limiting          |
| `ratelimit:api:{user_id}`                  | Counter       | 1m   | API rate limiting            |
| `lockout:{user_id}`                        | Flag          | 900s | Account lockout              |
| `circuit_breaker:{service}`                | String        | 5m   | External API circuit breaker |
| `dramatiq:*`                               | Various       | —    | Task broker queues           |

---

## 6. AI/ML Pipeline Summary

### 6.1 Model Inventory

| Model                              | Task                                                                   | Serving                  | Quantization | VRAM      |
| ---------------------------------- | ---------------------------------------------------------------------- | ------------------------ | ------------ | --------- |
| Qwen3-4B-Instruct                | RAG answers, profile extraction, summaries, remediation, ticket drafts | Ollama (:11434)          | 4-bit Q4_K_M | ~2–2.5 GB |
| BAAI/bge-m3                        | Architecture + article embeddings, query embedding                     | HuggingFace (in-process) | FP16         | ~1.2 GB   |
| BAAI/bge-reranker-v2-m3            | Cross-encoder chunk reranking (chatbot)                                | HuggingFace (in-process) | FP16         | ~1.2 GB   |
| ehsanaghaei/SecureBERT 2.0             | Cyber entity NER (malware, APT, tools, products)                       | HuggingFace (in-process) | FP32         | ~0.5 GB   |
| MoritzLaurer/mDeBERTa-v3-base-xnli | Zero-shot threat classification (9 categories)                         | HuggingFace (in-process) | FP32         | ~1 GB     |
| Regex Engine                       | IOC extraction (primary, always available)                             | Python stdlib            | —            | 0         |

### 6.2 Pipeline 1 — Architecture RAG

```
Upload (PDF/DOCX/TXT)
  → Text Extraction (PyMuPDF / python-docx / UTF-8)
  → Qwen3-4B Profile Extraction (JSON: zones, assets, services)
     - Temperature: 0.2
     - Max tokens: 1500
     - Retries: 5 (with regex fallback JSON parser)
  → Chunking (RecursiveCharacterTextSplitter, 512 tokens, 64 overlap)
  → BGE-M3 Embedding (1024-dim)
  → Qdrant Upsert (collection: arch_{user_id})
```

### 6.3 Pipeline 2 — CTI Ingestion

```
RSS/API Fetch
  → HTML Cleaning + Normalization
  → Deduplication (URL + SHA-256 hash)
  → Regex IOC Extraction (10 types)
  → SecureBERT 2.0 NER Enhancement (entities, confidence ≥0.7)
  → mDeBERTa Zero-Shot Classification (9 categories, confidence ≥0.5)
  → MITRE ATT&CK Keyword Mapping
  → NVD/EPSS/KEV CVE Enrichment
  → BGE-M3 Article Embedding → Qdrant
```

### 6.4 Pipeline 3 — Architecture ↔ Threat Matching

```
Article (technologies, CVEs, IOCs, ATT&CK techniques)
  × Architecture Profile (zones, assets, services)
  ─────────────────────────────────────────────────
  → Rule-based: product/service/zone/ATT&CK matching → points
  → Semantic: BGE-M3 cosine similarity (article ↔ profile) → points
  → Output: relevance_score (0–100) + matched_assets list
```

### 6.5 Pipeline 4 — Scoring Engine

```
Article Context + Architecture Match
  → Relevance Score (6 components, max 100 points)
  → Risk Score (6 components, max 100 points)
  → Severity = max(relevance, risk) mapped to LOW/MEDIUM/HIGH/CRITICAL
  → Template-based explanation text
  → Cache in PostgreSQL (per article + user)
```

### 6.6 Pipeline 5 — LLM Generation

```
Structured Evidence (scores, IOCs, CVEs, assets, ATT&CK)
  → Qwen3-4B-Instruct (Ollama)
     ├── Threat Summary (temp 0.3, max 768 tokens)
     ├── Remediation (temp 0.3, max 1024 tokens, NIST/CIS/MITRE refs)
     └── Ticket Draft (temp 0.3, max 512 tokens)
  → Quality Assessment (confidence score)
  → Cache: Redis (24h) + PostgreSQL (permanent)
  → Audit: llm_generations table
```

### 6.7 Qwen3-4B-Instruct Configuration

```yaml
# Ollama setup
ollama pull qwen3:4b-instruct

# .env configuration
OLLAMA_BASE_URL=http://host.docker.internal:11434   # Docker
OLLAMA_BASE_URL=http://localhost:11434               # Local dev
OLLAMA_MODEL=qwen3:4b-instruct

# Model parameters per task
profile_extraction:
  temperature: 0.2
  max_tokens: 1500
  retries: 5
  prompt_style: few-shot (JSON example in prompt)

chatbot_rag:
  temperature: 0.3
  max_tokens: 512
  history_window: 3 turns (6 messages)
  token_budget: ~4000 total
  prompt_style: system rules + few-shot

threat_summary:
  temperature: 0.3
  max_tokens: 768
  prompt_style: structured evidence input

remediation:
  temperature: 0.3
  max_tokens: 1024
  prompt_style: structured evidence + 1-shot example

ticket_draft:
  temperature: 0.3
  max_tokens: 512
  prompt_style: few-shot card format
```

---

## 7. External Integrations

| Service        | Endpoint                                             | Protocol   | Schedule                          | Trust       |
| -------------- | ---------------------------------------------------- | ---------- | --------------------------------- | ----------- |
| **CISA KEV**   | Known Exploited Vulnerabilities catalog              | HTTPS JSON | Every 6h                          | High        |
| **FIRST EPSS** | `https://api.first.org/data/v1/epss`                 | HTTPS JSON | Daily 02:00 UTC                   | High        |
| **NVD API**    | `https://services.nvd.nist.gov/rest/json/cves/2.0`   | HTTPS JSON | On CVE discovery                  | High        |
| **Trello API** | `https://api.trello.com/1/`                          | HTTPS REST | On ticket create + every 15m sync | —           |
| **RSS Feeds**  | BleepingComputer, Krebs, The Hacker News, US-CERT    | HTTPS XML  | Every 1h                          | Medium–High |
| **Ollama**     | `http://localhost:11434` (or `host.docker.internal`) | HTTP REST  | On demand                         | Local       |

### Default CTI Feed Sources

| Source            | Type       | Interval        | Trust Level |
| ----------------- | ---------- | --------------- | ----------- |
| CISA KEV          | API (JSON) | 6h              | High        |
| FIRST EPSS        | API (JSON) | Daily 02:00 UTC | High        |
| US-CERT           | RSS        | 1h              | High        |
| Krebs on Security | RSS        | 1h              | High        |
| BleepingComputer  | RSS        | 1h              | Medium      |
| The Hacker News   | RSS        | 1h              | Medium      |

---

## 8. Non-Functional Requirements

### 8.1 Performance Targets

| Metric                        | Target   |
| ----------------------------- | -------- |
| API response (p95)            | < 500 ms |
| Qdrant search                 | < 200 ms |
| LLM response start (SSE)      | < 3 s    |
| LLM total generation          | < 15 s   |
| CTI pipeline per article      | < 60 s   |
| Full ingestion (100 articles) | < 5 min  |
| Page load (frontend)          | < 2 s    |

### 8.2 Scalability

- Dramatiq workers: horizontally scalable
- PostgreSQL connection pooling (asyncpg)
- Qdrant: single-node sufficient for MVP
- Redis: single-node with maxmemory policy
- Stateless frontend (no server-side sessions)

### 8.3 Data Retention

| Data            | Retention            |
| --------------- | -------------------- |
| CTI articles    | 12 months            |
| Chat messages   | 90 days              |
| Audit logs      | 6 months             |
| LLM generations | 90 days              |
| Refresh tokens  | Until expired        |
| Redis cache     | Per-key TTL (1m–24h) |

---

## 9. Security Architecture

### 9.1 Authentication & Authorization

- **Passwords:** bcrypt cost factor 12 (~250 ms per hash)
- **Access tokens:** JWT HS256, 15-min expiry, includes sub (user_id), role, email, jti
- **Refresh tokens:** 7-day expiry, hashed in DB, one-time use with theft detection
- **RBAC:** Viewer (read) → Analyst (read + write) → Admin (all + settings)
- **Rate limiting:** 5 login attempts / 15 min per IP (Redis counter)
- **Account lockout:** 5 failures → 900s lockout (Redis flag)
- **CSRF:** Double-submit cookie pattern (HttpOnly refresh + readable CSRF cookie)

### 9.2 Data Security

- **Secrets:** `.env` files (never committed), Fernet encryption for integration keys
- **SQL injection:** Parameterized queries via SQLAlchemy ORM (no raw SQL)
- **XSS:** React automatic escaping + CSP headers
- **File upload:** Magic-byte validation, max 20 MB, UUID filenames, MIME whitelist
- **No `os.system()`:** subprocess only via controlled paths if absolutely needed
- **No external AI API calls:** All LLM/ML inference local

### 9.3 Audit Trail

- `audit_logs` table: all user actions (login, upload, create, update, delete)
- `llm_generations` table: every LLM call (prompt_version, input_tokens, output_tokens, latency)
- Request ID propagation across all log entries

---

## 10. Cross-Cutting Concerns

### 10.1 Error Handling

- Pydantic v2 validation on all request bodies
- Structured error responses: `{ "detail": "...", "error_code": "..." }`
- Standard HTTP status codes: 200, 201, 400, 401, 403, 404, 409, 423, 429, 500
- Global exception handlers in FastAPI middleware
- Circuit breakers for external APIs (3 retries, exponential backoff)

### 10.2 Logging

- Structured JSON logging (not plain text)
- Request ID generated per request, propagated to all service calls
- Log levels: DEBUG (dev), INFO (prod), WARNING (degraded), ERROR (failures)
- Sensitive data (passwords, tokens, API keys) never logged

### 10.3 Testing Strategy

| Level       | Framework           | Coverage Target                     | Notes                           |
| ----------- | ------------------- | ----------------------------------- | ------------------------------- |
| Unit        | pytest              | 100% for scoring, 80%+ for services | Mock external APIs, mock Ollama |
| Integration | pytest + TestClient | All API endpoints                   | Separate test database          |
| Property    | Hypothesis          | Scoring functions                   | Scores always in [0, 100]       |
| E2E         | Playwright          | Post-MVP                            | Deferred                        |

### 10.4 Docker Infrastructure

- Multi-stage builds (reduce image size)
- Non-root user in containers
- Health checks per service
- Pinned base images: `python:3.11-slim`, `node:20-alpine`
- Docker Compose for dev/demo orchestration

### 10.5 Backend Code Patterns

- **Layer separation:** Router → Service → Repository → Model
- **Async by default:** All routes async, `asyncio.to_thread` for sync operations
- **Dependency injection:** FastAPI `Depends()` for DB session, auth, config
- **Singleton models:** DB engine, Qdrant client, ML model instances — loaded once
- **Dramatiq for heavy work:** All LLM calls, external API fetches, file processing, embedding generation
- **N+1 prevention:** `selectinload()` / `joinedload()` for related entities

### 10.6 Frontend Code Patterns

- **React Query:** All server state (threats, tickets, articles, chat)
- **Zustand:** Only auth tokens and architecture status (minimal client state)
- **Loading skeletons:** Always show while fetching, never blank screens
- **Error boundaries:** Per-section, not per-page
- **Optimistic updates:** For ticket creation and status changes
- **Feature folders:** Co-located components, hooks, schemas per feature

### 10.7 API Design

- **Versioning:** All endpoints under `/api/v1/`
- **Naming:** Plural nouns (`/articles`, `/tickets`, `/iocs`)
- **Pagination:** `?page=1&per_page=20`, response includes `total`, `page`, `per_page`, `pages`
- **Filtering:** Query parameters (`?severity=high&category=ransomware`)
- **Sorting:** `?sort_by=published_at&sort_order=desc`

---

## 11. Resolved Design Decisions

These decisions were resolved from conflicting proposals in early design documents. They are **final** for the MVP.

| #   | Decision           | Resolution                                          | Rationale                                                 |
| --- | ------------------ | --------------------------------------------------- | --------------------------------------------------------- |
| 1   | Database schema    | Normalized (22+ tables) over monolithic             | Better query performance, module isolation                |
| 2   | Scoring model      | Additive points (0–100) over weighted percentages   | Transparent, explainable, debuggable                      |
| 3   | Severity ranges    | 0–39 LOW, 40–69 MEDIUM, 70–84 HIGH, 85–100 CRITICAL | Biases toward caution (HIGH threshold at 70)              |
| 4   | Combined severity  | `max(relevance, risk)` over average                 | Conservative — worst case drives action                   |
| 5   | LLM model          | Qwen3-4B-Instruct over 7B                         | Better VRAM fit (2.5 vs 5 GB), room for concurrent models |
| 6   | IOC extraction     | Regex-first, NER enhancement                        | Reliability + auditability over ML-only                   |
| 7   | Scoring method     | Pure Python, no LLM                                 | Deterministic, testable, no hallucination                 |
| 8   | Architecture limit | One document per user (MVP)                         | Simplifies UX and data isolation                          |
| 9   | Chat history       | 3 turns (6 messages) in context                     | Optimized for 4B token budget (~4000)                     |
| 10  | Prompt strategy    | Few-shot for 4B model tasks                         | 4B models benefit significantly from examples             |


