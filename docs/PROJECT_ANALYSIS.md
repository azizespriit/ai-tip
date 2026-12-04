# AI Threat Intelligence Platform (AI-TIP) — Technical Project Analysis

> **Document Type:** Technical Project Dossier  
> **Version:** 1.0  
> **Date:** 2026-04-02  
> **Audience:** Technical Reviewers, Academic Evaluators, Stakeholders, Handoff Recipients  
> **Classification:** Internal — Engineering

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Project Context](#2-project-context)
3. [Objectives](#3-objectives)
4. [Scope](#4-scope)
5. [Requirements Analysis](#5-requirements-analysis)
6. [High-Level Architecture](#6-high-level-architecture)
7. [Technical Stack](#7-technical-stack)
8. [Data Models / Domain Models](#8-data-models--domain-models)
9. [Workflows / Business Flows / System Flows](#9-workflows--business-flows--system-flows)
10. [Implementation Analysis](#10-implementation-analysis)
11. [API / Interfaces](#11-api--interfaces)
12. [Security Analysis](#12-security-analysis)
13. [Performance, Scalability, and Reliability](#13-performance-scalability-and-reliability)
14. [DevOps / Deployment / Environments](#14-devops--deployment--environments)
15. [Technical Risks and Weak Points](#15-technical-risks-and-weak-points)
16. [Recommendations](#16-recommendations)
17. [Current Project Maturity](#17-current-project-maturity)
18. [Conclusion](#18-conclusion)
19. [Appendix](#19-appendix)

---

## 1. Executive Summary

AI-TIP is a context-aware cybersecurity web platform that correlates real-time Cyber Threat Intelligence (CTI) against a user-specific IT architecture profile to produce prioritized, architecture-aware threat alerts and remediation guidance. Built as a university-level MVP by a 7-person team, it targets SOC (Security Operations Center) analysts who need to triage incoming threats against their actual infrastructure.

**What was built:**

- A FastAPI backend implementing a vertical-slice architecture across 8 domain modules, exposing ~45 REST endpoints with JWT/RBAC authentication
- A 5-stage Dramatiq-driven CTI ingestion pipeline (fetch → clean → extract → enrich → embed) with 9 background actors, circuit breakers, and multi-layer deduplication
- A RAG chatbot over user-uploaded architecture documents using LangGraph, BGE-M3 embeddings, BGE Reranker, and Qwen3-4B-Instruct LLM with SSE streaming
- An LLM-based architecture document profiling system that extracts structured zones, assets, and services from PDF/DOCX/TXT files
- A deterministic relevance/risk scoring engine with 12 weighted components
- A Next.js 16 frontend with TypeScript, Tailwind CSS 4, shadcn/ui, React Query, and Zustand — featuring role-segregated dashboards, threat explorer, IOC explorer, and real-time chatbot UI
- 23 PostgreSQL tables, 2 Qdrant vector collections, and Redis-backed caching/queuing/rate-limiting
- All AI models run locally — zero external AI API dependencies

**Technical value:** The project demonstrates a mature understanding of real-world cybersecurity operations, vertical-slice software architecture, event-driven processing pipelines, and practical AI/ML integration within hardware constraints (6–8 GB VRAM). The codebase is engineering-oriented, not a prototype sketch.

**Current maturity:** Advanced MVP — core features are implemented with production-grade patterns, but certain modules (scoring orchestration, ticket automation, dashboard statistics) remain stubs or partially wired.

---

## 2. Project Context

### 2.1 Background

SOC teams process threat intelligence from dozens of feeds — CISA advisories, NVD vulnerability disclosures, EPSS exploitation probability scores, RSS security news — and must correlate this data against their organization's specific infrastructure to determine what actually matters. Without architecture context, every threat appears equally urgent, leading to alert fatigue, missed critical vulnerabilities, and wasted analyst time.

AI-TIP was conceived as a university final-year project to address this gap with a functioning, technically serious platform that could plausibly extend toward production use. It is not a mockup or wireframe project; it implements real data pipelines, real ML inference, and real security controls.

### 2.2 Target Users and Actors

| Actor                  | Role                  | Interaction Model                                                                                                  |
| ---------------------- | --------------------- | ------------------------------------------------------------------------------------------------------------------ |
| **SOC Analyst**        | Primary user          | Uploads architecture documents, uses chatbot, reviews threats, investigates IOCs, creates tickets                  |
| **SOC Administrator**  | Platform operator     | Manages users, configures CTI feeds, manages Trello integration, triggers ingestion, views pipeline health         |
| **Viewer**             | Read-only stakeholder | Views dashboards, threat summaries, IOC statistics — no write operations                                           |
| **System (Automated)** | Background pipeline   | Fetches CTI feeds on schedule, processes articles through 5 stages, auto-creates tickets for HIGH/CRITICAL threats |

### 2.3 Problem Statement

Analysts lack a unified tool that:

1. Ingests heterogeneous CTI sources automatically
2. Correlates threats against their specific IT architecture (not generic severity)
3. Extracts IOCs, maps ATT&CK techniques, and enriches CVEs — without manual effort
4. Produces architecture-specific remediation guidance referencing known security frameworks
5. Automates ticket creation for threats exceeding severity thresholds
6. Provides a conversational interface for architecture-related questions

AI-TIP addresses all six gaps within a single platform, running entirely on local hardware without cloud AI dependencies.

---

## 3. Objectives

### 3.1 Business Objectives

- Reduce analyst triage time by automating threat–architecture correlation
- Eliminate alert fatigue through architecture-aware prioritization (relevance scoring)
- Provide actionable remediation guidance mapped to NIST SP 800-53, CIS Controls v8, and MITRE ATT&CK mitigations
- Automate ticket creation for high-severity threats to enforce SLA-based response
- Enable conversational interaction with architecture documentation for rapid context retrieval

### 3.2 Technical Objectives

- Implement a multi-stage, fault-tolerant CTI ingestion pipeline with idempotency and circuit breaker patterns
- Build a RAG system with hybrid retrieval (dense + lexical), cross-encoder reranking, and grounding validation
- Run all AI inference locally within 6–8 GB VRAM using quantized models (Qwen3-4B at Q4_K_M)
- Apply vertical-slice architecture for independent feature development across a 7-person team
- Enforce JWT/RBAC security with refresh token rotation, CSRF protection, rate limiting, and account lockout

### 3.3 Expected Outcomes

- Functional end-to-end pipeline: CTI ingestion → IOC extraction → scoring → remediation → ticketing
- Architecture-aware chatbot answering questions about the user's specific infrastructure
- Dashboard providing severity distribution, recent threats, and pipeline health
- Role-based access control enforced consistently across all 45+ API endpoints

---

## 4. Scope

### 4.1 In Scope

| Feature                                                                          | Status                               |
| -------------------------------------------------------------------------------- | ------------------------------------ |
| JWT authentication with RBAC (Admin/Analyst/Viewer)                              | Implemented                          |
| Architecture document upload (PDF/DOCX/TXT) with LLM-based structured extraction | Implemented                          |
| RAG chatbot with SSE streaming, source attribution, and conversation memory      | Implemented                          |
| 5-stage CTI pipeline (fetch, clean, extract, enrich, embed)                      | Implemented                          |
| Regex + SecureBERT NER IOC extraction (10 types)                                 | Implemented                          |
| mDeBERTa zero-shot article classification (9 categories)                         | Implemented                          |
| MITRE ATT&CK keyword-based technique mapping                                     | Implemented                          |
| CVE enrichment via NVD, EPSS, and CISA KEV                                       | Implemented                          |
| Deterministic relevance + risk scoring (12 components)                           | Implemented                          |
| Deterministic remediation generation with framework references                   | Implemented                          |
| Ticket automation (Trello integration)                                           | Partially Implemented (backend stub) |
| Dark-themed cybersecurity dashboard (Next.js 16)                                 | Implemented                          |
| All AI models running locally via Ollama/HuggingFace                             | Implemented                          |

### 4.2 Out of Scope

- MISP integration (STIX/TAXII import/export)
- SIEM/SOAR webhook integration (Shuffle, ELK)
- SSO/MFA and multi-tenant isolation
- ML-adaptive scoring (model learning from analyst feedback)
- IOC aging, deduplication across articles, and reputation scoring
- Image/OCR processing for architecture diagrams
- End-to-end (E2E) automated testing
- Production deployment infrastructure (Kubernetes, cloud hosting)

### 4.3 Assumptions

- Users have access to a machine with at least 6 GB VRAM (GTX 1660 or equivalent) for local AI inference
- Ollama is pre-installed and running with the Qwen3-4B-Instruct model pulled
- Architecture documents are in English and contain structured descriptions of IT infrastructure
- External CTI sources (CISA, NVD, EPSS, RSS feeds) are reachable from the deployment environment
- PostgreSQL, Redis, and Qdrant are deployed via the provided Docker Compose configuration

### 4.4 Constraints

| Constraint                   | Impact                                                                                                                               |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| **7-person university team** | Limited bandwidth for comprehensive testing; some modules are stubs                                                                  |
| **6–8 GB VRAM target**       | Forced adoption of 4B parameter model (Qwen3-4B) instead of 7B+ with adaptations to prompt length, retry logic, and output structure |
| **No cloud AI APIs**         | All inference must run locally, increasing deployment complexity and limiting model quality                                          |
| **MVP timeline**             | Ticket automation, dashboard statistics, and scoring orchestration remain incomplete                                                 |
| **Single-node architecture** | No horizontal scaling, no HA, no multi-region — acceptable for MVP demonstration                                                     |

---

## 5. Requirements Analysis

### 5.1 Functional Requirements

#### Authentication & Authorization

| Requirement                                                | Status          | Evidence                                                                                                                    |
| ---------------------------------------------------------- | --------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Email/password registration with validation                | **Implemented** | `POST /api/v1/auth/register` with Pydantic validation; bcrypt hashing (configurable cost factor)                            |
| JWT access token (15-min) + refresh token (7-day)          | **Implemented** | PyJWT HS256 tokens; refresh token stored as SHA-256 hash in `refresh_tokens` table                                          |
| HttpOnly refresh cookie with CSRF double-submit            | **Implemented** | Cookie helpers in auth service; CSRF token validated via `X-CSRF-Token` header on refresh/logout                            |
| RBAC on every endpoint (Admin/Analyst/Viewer)              | **Implemented** | `RoleGuard` components on frontend; backend dependency injection verifying token role claim against per-route allowed roles |
| Login rate limiting (5 attempts/15 min per IP)             | **Implemented** | Redis counter with TTL (`ratelimit:login:{ip}`)                                                                             |
| Account lockout (5 failures → 900s cooldown)               | **Implemented** | Redis flag (`lockout:{user_id}`) with 900s TTL                                                                              |
| Refresh token theft detection (revoke all on reuse)        | **Implemented** | If a revoked refresh token is presented, all tokens for that user are revoked                                               |
| Admin user management (activate/deactivate, roles, delete) | **Implemented** | `GET/PATCH/DELETE /auth/users/{id}` and `POST /auth/users/bulk-delete`; frontend `UserManagementPage` with bulk actions     |

#### Architecture Upload & Profiling

| Requirement                                                       | Status          | Evidence                                                                                                                               |
| ----------------------------------------------------------------- | --------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Accept PDF, DOCX, TXT uploads (max 20 MB)                         | **Implemented** | File upload endpoint with MIME detection via `python-magic`, size check, SHA-256 hashing                                               |
| Magic-byte file type validation                                   | **Implemented** | MIME validation against configurable whitelist (`allowed_upload_mimes` in settings)                                                    |
| LLM-based structured profile extraction (zones, assets, services) | **Implemented** | Multi-stage Qwen pipeline: document classification → LLM JSON extraction with few-shot prompts → Pydantic validation                   |
| Semantic chunking and Qdrant embedding                            | **Implemented** | `RecursiveCharacterTextSplitter` (512 tokens, 64 overlap) → BGE-M3 1024-dim → Qdrant `arch_{user_id}` collection                       |
| Processing status tracking with progress                          | **Implemented** | 7-state status enum (uploaded → extracting → analyzing → embedding → completed/completed_partial/failed) with `progress_percent` field |
| One architecture per user (latest replaces previous)              | **Implemented** | UNIQUE constraint on `user_id` in `architecture_documents`; old Qdrant collection deleted on re-upload                                 |
| Retry failed processing with Redis lock                           | **Implemented** | `POST /architecture/retry/{document_id}` with Redis lock clear                                                                         |
| Architecture template and checklist generation                    | **Implemented** | `GET /architecture/template` returns structured guidance                                                                               |

#### RAG Chatbot

| Requirement                                    | Status          | Evidence                                                                                                                             |
| ---------------------------------------------- | --------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Multi-turn conversation with 3-turn history    | **Implemented** | Last N turns loaded from `chat_messages`, configurable via `chatbot_max_history_turns`                                               |
| Query reformulation for follow-up questions    | **Implemented** | Lightweight LLM call to reformulate context-dependent questions before retrieval                                                     |
| Hybrid retrieval (dense + lexical) with fusion | **Implemented** | Configurable `chatbot_dense_top_k=24`, `chatbot_lexical_top_k=24`, `chatbot_fusion_top_k=18`                                         |
| Cross-encoder reranking (BGE Reranker v2-m3)   | **Implemented** | Top-18 → rerank → top `chatbot_rerank_top_k=8` with configurable threshold                                                           |
| SSE token-by-token streaming                   | **Implemented** | Server: FastAPI `StreamingResponse`; Client: manual `ReadableStream` parser (not `EventSource`) for POST-based SSE with auth headers |
| Source attribution with chunk references       | **Implemented** | `sources_json` (JSONB) stored per message; `SourcesPanel` component on frontend                                                      |
| Graceful fallback if no relevant chunks        | **Implemented** | Fallback response when no chunks pass reranking threshold                                                                            |
| Grounding validation                           | **Implemented** | `GroundingValidator` checks answer grounding against retrieved evidence                                                              |
| Topic policy and intent classification         | **Implemented** | `TopicPolicyService` and `IntentType` classify user queries for safety/relevance                                                     |
| Architecture access guard                      | **Implemented** | `ArchitectureAccessGuard` verifies user has uploaded architecture before allowing chat                                               |
| Session and message idempotency                | **Implemented** | `idempotency_key` column with UNIQUE constraint; session locking to prevent concurrent writes                                        |
| Telemetry and health monitoring                | **Implemented** | `/chat/health` and `/chat/telemetry` endpoints; `ChatbotMetrics` tracking latency and throughput                                     |

#### CTI Ingestion Pipeline

| Requirement                                                 | Status          | Evidence                                                                                  |
| ----------------------------------------------------------- | --------------- | ----------------------------------------------------------------------------------------- |
| 5-stage pipeline (fetch → clean → extract → enrich → embed) | **Implemented** | 8 Dramatiq actors across 4 queues (`ingestion`, `processing`, `enrichment`, `embedding`)  |
| RSS feed ingestion on configurable schedule                 | **Implemented** | APScheduler dispatching `run_cti_due_sources` at configurable intervals                   |
| CISA KEV catalog sync                                       | **Implemented** | Separate schedule (every 360 minutes); API subtype discrimination (`kev`/`epss`)          |
| EPSS score ingestion (daily)                                | **Implemented** | CronTrigger at 02:00 UTC; `stage4_refresh_epss_all_cves` actor for bulk updates           |
| URL canonicalization before deduplication                   | **Implemented** | `canonical_url` field; tracking parameter removal; UNIQUE constraint                      |
| Full article page fetch when RSS incomplete                 | **Implemented** | `ArticlePageFetchService` fetches full page content                                       |
| Raw artifact preservation for audit/replay                  | **Implemented** | `cti_raw_artifacts` table with full fetch metadata, status, and raw payload               |
| HTML cleaning via Trafilatura/Readability-lxml              | **Implemented** | Multi-fallback: Trafilatura → readability-lxml → DOM extraction; `cleaned_content` stored |
| Content quality and truncation signals                      | **Implemented** | `is_probably_truncated`, `cti_keyword_density`, `usability_decision` fields               |
| Language detection (English-only for MVP)                   | **Implemented** | `langdetect` library; `language` field; rejection of non-English content                  |
| 3-layer deduplication (URL + SHA-256 + pre-dedup)           | **Implemented** | UNIQUE on `canonical_url`, UNIQUE on `content_hash`, idempotency check before dispatch    |
| Regex IOC extraction (10 types) + defanging                 | **Implemented** | 10 IOC type patterns with defanging normalization (hxxp, [.], [@])                        |
| SecureBERT NER for cyber entities                           | **Implemented** | 5 entity types (malware, APT group, tool, product, vendor); confidence ≥ 0.7 threshold    |
| mDeBERTa zero-shot classification (9 categories)            | **Implemented** | Multi-label classification; confidence ≥ 0.5; top tags stored in `cti_article_tags`       |
| MITRE ATT&CK technique mapping                              | **Implemented** | Evidence-based mapping + keyword fallback; `mapping_method` and `evidence_span` tracked   |
| NVD CVE enrichment (CVSS, CPE)                              | **Implemented** | NVD API queries with provenance tracking (`nvd_provenance` JSONB)                         |
| EPSS probability scoring                                    | **Implemented** | EPSS API integration with provenance JSONB; bulk refresh actor                            |
| KEV active exploitation flag                                | **Implemented** | `in_kev` boolean with `kev_date_added` and `kev_provenance`                               |
| BGE-M3 article embedding → Qdrant                           | **Implemented** | 1024-dim vectors in `cti_articles` collection                                             |
| Circuit breakers for external APIs                          | **Implemented** | Redis-backed state machine (closed → open → half-open); 5-min cooldown                    |
| Ingestion job tracking                                      | **Implemented** | `ingestion_jobs` table with fetched/processed/failed counters                             |
| Admin source management API                                 | **Implemented** | Full CRUD on `/cti/sources` with trust level and schedule configuration                   |

#### Scoring Engine

| Requirement                                    | Status                    | Evidence                                                                                |
| ---------------------------------------------- | ------------------------- | --------------------------------------------------------------------------------------- |
| Relevance score (0–100) with 6 components      | **Implemented**           | Scoring model + service defined; `threat_scores` table with `score_breakdown` JSONB     |
| Risk score (0–100) with 6 components           | **Implemented**           | Same infrastructure                                                                     |
| Severity derivation (LOW/MEDIUM/HIGH/CRITICAL) | **Implemented**           | `severity_label` enum derived from max(relevance, risk)                                 |
| Template-based explanation                     | **Implemented**           | `score_explanation` TEXT field                                                          |
| Score distribution endpoint                    | **Implemented**           | `GET /scoring/distribution` returns severity counts                                     |
| Admin-triggered recalculation                  | **Implemented**           | `POST /scoring/recalculate` returns 202 Accepted                                        |
| Architecture match storage                     | **Implemented**           | `architecture_matches` table with match_type with confidence                            |
| Automatic re-scoring on architecture re-upload | **Partially Implemented** | Endpoint exists; orchestration between upload completion and re-scoring not fully wired |

#### Remediation Generation

| Requirement                                           | Status             | Evidence                                                                                                                                            |
| ----------------------------------------------------- | ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| Generate structured remediation from article evidence | **Implemented**    | Deterministic generation from CVEs, IOCs, tags in current implementation                                                                            |
| Reference NIST/CIS/MITRE frameworks                   | **Implemented**    | Template-based references in generated content                                                                                                      |
| Cache in Redis (24h TTL)                              | **Not Verifiable** | Redis caching configured in settings but current remediation service uses deterministic generation without explicit Redis caching layer             |
| Persist in PostgreSQL                                 | **Implemented**    | `remediations` table with confidence, model metadata                                                                                                |
| Analyst edit/annotate                                 | **Implemented**    | `PATCH /remediations/{article_id}` updates content and sets `is_edited=true`                                                                        |
| Regeneration endpoint                                 | **Implemented**    | `POST /remediations/{article_id}/generate`                                                                                                          |
| LLM-based generation (Qwen3-4B)                       | **Missing**        | Current implementation uses deterministic template-based generation, not LLM. Documentation specifies Qwen3-4B. Gap between doc and implementation. |

#### Ticket Automation

| Requirement                                | Status                    | Evidence                                                                                                         |
| ------------------------------------------ | ------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Auto-create Trello cards for HIGH/CRITICAL | **Missing**               | Tickets router exists; backend actor is a placeholder stub with no business logic                                |
| Manual ticket creation                     | **Partially Implemented** | Frontend `CreateTicketDialog` and hooks exist; backend `POST /tickets` endpoint exists but may be non-functional |
| Fernet-encrypted API keys at rest          | **Implemented**           | `integration_configs` table with `config_encrypted` BYTEA column; `cryptography` package in requirements         |
| Bidirectional Trello sync (15 min)         | **Missing**               | No sync actor implemented; scheduler does not include a Trello sync job                                          |
| Ticket status management                   | **Partially Implemented** | Frontend UI exists; backend status update endpoint defined but Trello integration logic absent                   |

### 5.2 Non-Functional Requirements

| Requirement                     | Status             | Evidence                                                                                  |
| ------------------------------- | ------------------ | ----------------------------------------------------------------------------------------- |
| API response p95 < 500 ms       | **Not Verifiable** | No load testing or latency monitoring infrastructure observed                             |
| LLM response start < 3 s        | **Addressed**      | SSE streaming starts as soon as first token generated; actual latency depends on hardware |
| CTI pipeline per article < 60 s | **Addressed**      | Pipeline is async with separate stages; actual throughput not measured                    |
| Page load < 2 s                 | **Not Verifiable** | No frontend performance measurements observed                                             |
| 12-month CTI article retention  | **Addressed**      | Data retention policy documented; no automated cleanup job implemented                    |

### 5.3 Security Requirements

| Requirement                          | Status          | Evidence                                                                             |
| ------------------------------------ | --------------- | ------------------------------------------------------------------------------------ |
| Bcrypt password hashing (cost 12)    | **Implemented** | `passlib.CryptContext` with configurable cost via `bcrypt_cost` setting              |
| JWT HS256 with configurable secret   | **Implemented** | `jwt_secret_key` from environment; PyJWT encode/decode                               |
| HttpOnly + Secure cookies            | **Implemented** | Cookie helpers with configurable `cookie_secure`, `cookie_samesite`, `cookie_domain` |
| CSRF double-submit protection        | **Implemented** | CSRF token in readable cookie; validated via header on refresh/logout                |
| Rate limiting on login               | **Implemented** | Redis-backed counter with configurable attempts/window                               |
| Account lockout                      | **Implemented** | Redis-backed lockout flag with configurable duration                                 |
| File upload validation (magic bytes) | **Implemented** | `python-magic` MIME detection; extension not trusted                                 |
| Encrypted secrets at rest (Fernet)   | **Implemented** | For Trello integration credentials                                                   |
| Audit logging                        | **Implemented** | `audit_logs` table with user, action, resource, request_id                           |
| LLM generation audit trail           | **Implemented** | `llm_generations` table tracking model, tokens, latency, status                      |

### 5.4 Performance / Scalability Requirements

| Requirement                            | Status             | Evidence                                                                              |
| -------------------------------------- | ------------------ | ------------------------------------------------------------------------------------- |
| Dramatiq workers horizontally scalable | **Implemented**    | Stateless workers; `--processes 2 --threads 4` in Docker; multiple instances possible |
| PostgreSQL connection pooling          | **Implemented**    | Both sync (psycopg) and async (asyncpg) session factories in `session.py`             |
| Single-node Qdrant sufficient for MVP  | **Implemented**    | Single Qdrant container in Docker Compose                                             |
| Redis maxmemory policy                 | **Not Configured** | Redis runs with default config; no explicit maxmemory or eviction policy              |
| Stateless frontend                     | **Implemented**    | No server-side sessions; JWT in localStorage; refresh in cookie                       |

### 5.5 Reliability / Availability Requirements

| Requirement                                  | Status          | Evidence                                                                                               |
| -------------------------------------------- | --------------- | ------------------------------------------------------------------------------------------------------ |
| Circuit breakers for external APIs           | **Implemented** | Redis-backed state machine with configurable thresholds and cooldown                                   |
| Health check endpoints                       | **Implemented** | `GET /health` and `GET /health/ready` checking Redis, PostgreSQL, Qdrant, Ollama                       |
| Container health checks                      | **Implemented** | Redis (`redis-cli ping`), PostgreSQL (`pg_isready`) health checks in Docker Compose                    |
| Graceful degradation on model unavailability | **Implemented** | Chatbot returns explicit error; IOC extraction falls back to regex-only; categories default to "Other" |
| Idempotent operations                        | **Implemented** | UNIQUE constraints on key tables; chatbot idempotency keys; CTI deduplication                          |

### 5.6 Observed Gaps or Ambiguities in Requirements

| Gap                                                | Severity | Description                                                                                                                                                                                                  |
| -------------------------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Remediation LLM vs. deterministic mismatch         | Medium   | Documentation specifies Qwen3-4B for remediation generation; actual implementation uses deterministic template-based approach. This is functionally acceptable but diverges from specification.              |
| Dashboard statistics not wired                     | Low      | Frontend hooks return hardcoded zeros for dashboard stats. Backend does not expose a dedicated stats aggregation endpoint.                                                                                   |
| Ticket automation is a stub                        | High     | Core feature documented extensively but backend has placeholder actors with no business logic.                                                                                                               |
| Scoring ↔ architecture recalculation orchestration | Medium   | `POST /scoring/recalculate` exists but automatic triggering on architecture re-upload is not wired.                                                                                                          |
| Data retention automation                          | Low      | Retention periods documented but no cleanup cron jobs implementation.                                                                                                                                        |
| Document Builder feature undocumented              | Low      | Frontend has a complete `document-builder` feature module with session-based Q&A flow. No corresponding backend module or documentation exists. The feature's intended purpose and API contract are unclear. |

---

## 6. High-Level Architecture

### 6.1 Architectural Style

AI-TIP follows a **layered, vertical-slice architecture** with event-driven background processing:

- **Presentation Layer:** Next.js 16 SPA with App Router, communicating via REST + SSE
- **Application Layer:** FastAPI with 8 domain slices, each containing models, services, routes, and DTOs
- **Worker Layer:** Dramatiq actors consuming from Redis queues, executing multi-stage processing pipelines
- **Data Layer:** PostgreSQL (relational), Qdrant (vector), Redis (cache/broker/rate-limiter)
- **AI Layer:** Ollama (LLM) + HuggingFace in-process models (embeddings, NER, classification, reranking)

### 6.2 System Component Map

```
┌─────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                        │
│  Next.js 16 · TypeScript · Tailwind CSS 4 · shadcn/ui       │
│  React Query (server state) · Zustand (client auth/sidebar) │
│  43 shadcn primitives · 11 feature modules · Role-based UI  │
└─────────────────────────┬───────────────────────────────────┘
                          │ REST (JSON) + SSE (streaming)
┌─────────────────────────▼───────────────────────────────────┐
│                    APPLICATION LAYER                         │
│  FastAPI 0.115 · Pydantic v2 · SQLAlchemy 2.0               │
│  Global exception middleware · CORS · JWT/RBAC dependencies  │
│                                                              │
│  auth│architecture│chatbot│cti│ioc│scoring│remediation│tickets│
│  (~45 endpoints across 8 slice routers)                      │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                    WORKER LAYER (Dramatiq + Redis)            │
│  9 actors · 5 queues · Architecture parser · CTI 5-stage     │
│  Heartbeat · EPSS refresh · Source health management         │
└───────┬─────────────┬───────────────┬────────────┬──────────┘
        │             │               │            │
  ┌─────▼─────┐ ┌─────▼─────┐ ┌──────▼─────┐ ┌───▼────────┐
  │PostgreSQL │ │  Qdrant   │ │   Redis    │ │  Ollama    │
  │  16       │ │ (vector)  │ │ 7 (cache/  │ │ Qwen3-4B  │
  │ 23 tables │ │ 2 colls   │ │  MQ/rate)  │ │ :11434     │
  └───────────┘ └───────────┘ └────────────┘ └────────────┘
        │
  ┌─────▼────────────────────────────────────────────────────┐
  │                EXTERNAL SERVICES                          │
  │ CISA KEV · FIRST EPSS · NVD API · RSS Feeds · Trello API │
  └──────────────────────────────────────────────────────────┘
```

### 6.3 Key Design Decisions and Rationale

| Decision                                          | Rationale                                                                                                                                                     |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Vertical-slice architecture** (not layered MVC) | 7-person team working in parallel on independent features; each slice owns its models, services, routes, and DTOs; reduces merge conflicts and coupling       |
| **Dramatiq over Celery** for task queue           | Lighter weight, simpler API, native Redis support, better exception handling; sufficient for MVP scale                                                        |
| **Qwen3-4B (4-bit) over larger models**           | Fits 6 GB VRAM with headroom for embedding/reranking models running simultaneously; 32k context window sufficient for all tasks                               |
| **Local AI inference (no cloud APIs)**            | University constraint: no data leaves the local network; also eliminates recurring API costs and latency                                                      |
| **Qdrant over Chroma/Milvus**                     | Production-grade vector DB with filtering, good Python SDK, Docker-native; per-user architecture collections provide natural tenant isolation                 |
| **Deterministic scoring (no LLM)**                | Reproducibility requirement: same inputs must produce same scores; eliminates LLM variance for security-critical decisions                                    |
| **SSE over WebSocket for chatbot**                | Simpler implementation for unidirectional streaming; no bidirectional communication needed; works with standard HTTP infrastructure                           |
| **Redis as unified infrastructure**               | Single service handles caching, rate limiting, account lockout, circuit breaker state, Dramatiq broker, and session management; reduces deployment complexity |

---

## 7. Technical Stack

### 7.1 Frontend

| Component    | Technology                         | Version          | Purpose                                                              |
| ------------ | ---------------------------------- | ---------------- | -------------------------------------------------------------------- |
| Framework    | Next.js (App Router)               | 16.1.6           | React framework with SSR, file-based routing                         |
| Language     | TypeScript                         | ^5               | Type safety across the entire frontend                               |
| UI Runtime   | React + ReactDOM                   | 19.2.3           | Latest React with concurrent features                                |
| Styling      | Tailwind CSS                       | ^4               | Utility-first CSS; dark cybersecurity theme                          |
| UI Library   | shadcn/ui + Radix UI               | ^4.0.6 / ^1.4.3  | 43 accessible UI primitives (buttons, dialogs, tables, sheets, etc.) |
| Server State | TanStack React Query               | ^5.90.21         | Data fetching, caching, cache invalidation; ~30 query hooks          |
| Client State | Zustand                            | ^5.0.11          | Lightweight stores for auth and sidebar state                        |
| Forms        | React Hook Form + Zod              | ^7.71.2 / ^4.3.6 | Declarative form management with schema validation                   |
| Animation    | Motion (Framer fork)               | ^12.35.2         | Page transitions and micro-interactions                              |
| Charts       | Recharts                           | ^2.15.4          | Score gauges, severity distribution charts                           |
| Icons        | Lucide React, Heroicons, Hugeicons | —                | Multiple icon libraries for UI variety                               |
| Toasts       | Sonner                             | ^2.0.7           | Notification toasts                                                  |
| Theming      | next-themes                        | ^0.4.6           | Light/dark/system theme switching                                    |

**Technology justification:** Next.js 16 with App Router provides a modern React foundation with server components and streaming support. React Query eliminates manual cache management for the 30+ API calls. shadcn/ui gives accessible, customizable components without framework lock-in. Zustand is intentionally minimal — only auth state and sidebar collapse state warrant client-side stores; everything else flows through React Query.

### 7.2 Backend

| Component   | Technology              | Version       | Purpose                                            |
| ----------- | ----------------------- | ------------- | -------------------------------------------------- |
| Framework   | FastAPI                 | 0.115.0       | ASGI web framework with automatic OpenAPI docs     |
| Language    | Python                  | 3.13 (Docker) | Runtime for backend application and ML models      |
| ORM         | SQLAlchemy              | 2.0.31        | Both sync and async session support                |
| Migrations  | Alembic                 | 1.13.2        | 10 versioned migrations with named convention      |
| Validation  | Pydantic v2             | 2.8.2         | Request/response schema validation                 |
| Task Queue  | Dramatiq + Redis        | 1.17.1        | Background actors with retry, named queues         |
| Scheduler   | APScheduler             | 3.10.4        | Cron and interval triggers for pipeline scheduling |
| HTTP Client | httpx                   | 0.27.0        | Async HTTP for external APIs and Ollama            |
| Logging     | structlog               | 24.4.0        | Structured JSON logging                            |
| Auth        | PyJWT + passlib[bcrypt] | 2.9.0 / 1.7.4 | JWT token management and password hashing          |
| Crypto      | cryptography (Fernet)   | 43.0.1        | Symmetric encryption for stored API keys           |

### 7.3 Data Layer

| Store                     | Technology | Version         | Role                                                                                                     |
| ------------------------- | ---------- | --------------- | -------------------------------------------------------------------------------------------------------- |
| Relational DB             | PostgreSQL | 16              | 23 tables across 8 modules; JSONB for flexible schemas                                                   |
| Vector DB                 | Qdrant     | Latest (Docker) | Per-user architecture chunks + shared CTI article embeddings                                             |
| Cache / MQ / Rate Limiter | Redis      | 7               | Dramatiq broker, response caching (24h TTL), login rate limiting, account lockout, circuit breaker state |

### 7.4 AI/ML Models

| Model                              | Parameters | Quantization        | Serving                | VRAM      | Task                                                                            |
| ---------------------------------- | ---------- | ------------------- | ---------------------- | --------- | ------------------------------------------------------------------------------- |
| Qwen3-4B-Instruct                  | 4B         | Q4_K_M (4-bit GGUF) | Ollama (:11434)        | ~2–2.5 GB | RAG answers, profile extraction, remediation (planned), ticket drafts (planned) |
| BAAI/bge-m3                        | ~568M      | FP16                | HuggingFace in-process | ~1.2 GB   | Embedding for architecture chunks, CTI articles, search queries                 |
| BAAI/bge-reranker-v2-m3            | ~560M      | FP16                | HuggingFace in-process | ~1.2 GB   | Cross-encoder reranking in chatbot RAG pipeline                                 |
| ehsanaghaei/SecureBERT 2.0         | ~110M      | FP32                | HuggingFace in-process | ~0.5 GB   | Cyber entity NER (malware, APT, tools, products, vendors)                       |
| MoritzLaurer/mDeBERTa-v3-base-xnli | ~435M      | FP32                | HuggingFace in-process | ~1 GB     | Zero-shot article classification (9 threat categories)                          |

**Total VRAM: ~6–6.5 GB** — fits GTX 1660 (6 GB) with careful model scheduling.

### 7.5 Infrastructure & Tooling

| Component         | Technology                                                                        |
| ----------------- | --------------------------------------------------------------------------------- |
| Containerization  | Docker + Docker Compose                                                           |
| Document Parsing  | PyMuPDF (PDF), python-docx (DOCX), python-magic (MIME)                            |
| HTML Extraction   | Trafilatura (primary), readability-lxml (fallback), BeautifulSoup4                |
| Text Processing   | ftfy (Unicode normalization), langdetect (language detection), chardet (encoding) |
| Vector Processing | LangChain text splitters, sentence-transformers                                   |
| LLM Orchestration | LangGraph (state machine), LangChain                                              |
| Feed Parsing      | feedparser (RSS/Atom)                                                             |
| NLP Tokenization  | tiktoken (token counting)                                                         |

---

## 8. Data Models / Domain Models

### 8.1 Entity Summary

The system implements **23 PostgreSQL tables** organized across 8 domain slices, **2 Qdrant vector collections**, and **10 Redis key patterns**.

### 8.2 Auth Domain (2 Tables)

**`users`** — Core user identity and access control.

| Field                      | Type         | Constraints                          | Purpose           |
| -------------------------- | ------------ | ------------------------------------ | ----------------- |
| `id`                       | UUID         | PK, auto-generated                   | User identifier   |
| `email`                    | VARCHAR(255) | UNIQUE, NOT NULL                     | Login identity    |
| `hashed_password`          | VARCHAR(255) | NOT NULL                             | Bcrypt hash       |
| `full_name`                | VARCHAR(255) | NOT NULL                             | Display name      |
| `role`                     | ENUM         | admin/analyst/viewer, DEFAULT viewer | RBAC control      |
| `is_active`                | BOOLEAN      | DEFAULT TRUE                         | Account status    |
| `last_login_at`            | TIMESTAMPTZ  | Nullable                             | Audit tracking    |
| `created_at`, `updated_at` | TIMESTAMPTZ  | Auto-managed                         | Temporal tracking |

**`refresh_tokens`** — JWT refresh token persistence for rotation and theft detection. Stores SHA-256 hash; supports revocation; partial index on non-revoked tokens for efficient lookup.

### 8.3 Architecture Domain (6 Tables)

**`architecture_documents`** — Upload tracking with 7-state processing lifecycle.

Key fields: `user_id` (UNIQUE — one doc per user), `status` (uploaded → extracting → analyzing → embedding → completed | completed_partial | failed), `progress_percent`, `document_class`, `document_class_confidence`, `warning_summary`, `profile_confidence`.

**`architecture_profiles`** — JSONB storage of LLM-extracted structured profile. Full `ArchitectureProfile` object (zones, assets, services, technologies, security controls). Versioned for re-uploads.

**`architecture_zones`** — Normalized zone records (DMZ, internal, cloud, IoT, SCADA). Supports the scoring engine's zone-matching component.

**`architecture_assets`** — Normalized assets within zones with vendor, product, version, CPE, criticality classification, and exposed services array. CPE field enables exact CVE matching.

**`architecture_services`** — Per-asset service records (name, protocol, port, exposure status). UNIQUE on `(asset_id, service_name, protocol, port)`.

**`architecture_chunks`** — Text fragments stored for Qdrant embedding tracking. UNIQUE on `(document_id, chunk_index)` with `qdrant_point_id` reference.

**Lifecycle:** Upload → text extraction → LLM profile extraction (with classification) → chunk splitting → Qdrant embedding → completion. Each stage updates `status` and `progress_percent`.

### 8.4 CTI Domain (10 Tables)

**`cti_sources`** — Feed configuration with type discrimination (`rss`/`api`/`manual`), `api_subtype` (`kev`/`epss`), trust level, fetch interval, and health tracking. CHECK constraint links `api_subtype` to `source_type=api`.

**`cti_articles`** — Central CTI entity with 7-state pipeline lifecycle (raw → cleaned → extracted → enriched → embedded | failed | rejected). Includes content quality signals (`is_probably_truncated`, `cti_keyword_density`, `usability_decision`), cleaner provenance JSONB, and `canonical_url` for robust deduplication.

**`cti_raw_artifacts`** — Stage 1 audit trail. Preserves raw fetch response data (HTML, JSON payload, HTTP status, fetch status) for replay and debugging. Partial unique index on `(source_id, source_item_id)`.

**`iocs`** — Indicators of Compromise with 10 type variants (ipv4, ipv6, domain, url, md5, sha1, sha256, cve, email, filename). Tracks extraction method (regex/ner/manual), confidence, whitelisting status, and surrounding context text. UNIQUE on `(article_id, ioc_type, value)`.

**`threat_entities`** — NER-extracted cyber entities (malware, APT group, tool, product, vendor) with confidence ≥ 0.7 and extraction model tracking.

**`cti_article_tags`** — Zero-shot classification labels with confidence scores and model version.

**`cti_article_attack_techniques`** — MITRE ATT&CK mappings with `mapping_method` (evidence vs. keyword_fallback), `evidence_span`, and confidence tracking.

**`cves`** — CVE records enriched from NVD (CVSS, CPE matches), EPSS (exploitation probability), and KEV (active exploitation flag). Provenance JSONB fields (`nvd_provenance`, `epss_provenance`, `kev_provenance`) enable audit and data lineage tracking.

**`article_cves`** — Many-to-many junction linking articles to CVEs.

**`ingestion_jobs`** — Pipeline execution tracking with fetched/processed/failed counters and status lifecycle.

### 8.5 Scoring Domain (2 Tables)

**`threat_scores`** — Per-user, per-article relevance (0–100) and risk (0–100) scores with severity label. `score_breakdown` JSONB stores individual component values. UNIQUE on `(article_id, user_id)`.

**`architecture_matches`** — Individual asset matches between threat articles and architecture profiles. Tracks match type (product/vendor/technology/cpe/service), confidence, and matched text.

### 8.6 Remediation Domain (2 Tables)

**`remediations`** — Generated guidance with confidence score, model metadata, edit tracking, and prompt version. UNIQUE on `(article_id, user_id)`.

**`llm_generations`** — Audit trail for all LLM calls across the platform (architecture profile, chatbot, remediation, ticket drafts). Tracks input/output tokens, latency, status, and model name.

### 8.7 Chatbot Domain (2 Tables)

**`chat_sessions`** — Conversation containers with message count tracking.

**`chat_messages`** — Individual messages with role, status lifecycle (pending → in_progress → completed | failed), sources JSONB, retrieval trace JSONB, idempotency key, model metadata, and performance metrics (input/output tokens, latency).

### 8.8 Tickets Domain (3 Tables)

**`tickets`** — Ticket records with Trello integration fields (external_id, external_url), severity, 6-state status lifecycle, auto-creation flag, and SLA due dates. UNIQUE on `(article_id, user_id, provider)`.

**`integration_configs`** — Encrypted API credentials (Fernet) for external integrations. UNIQUE on `(user_id, provider)`.

**`audit_logs`** — General-purpose audit trail: user ID, action, resource type/ID, details JSONB, request ID.

### 8.9 Qdrant Vector Collections

| Collection          | Naming           | Dimensions    | Distance | Payload                                                  |
| ------------------- | ---------------- | ------------- | -------- | -------------------------------------------------------- |
| Architecture chunks | `arch_{user_id}` | 1024 (BGE-M3) | Cosine   | text, chunk_idx, section, page, zone, asset, document_id |
| CTI articles        | `cti_articles`   | 1024 (BGE-M3) | Cosine   | article_id, title, source, published_at, category        |

### 8.10 Redis Key Patterns

| Pattern                                    | Type          | TTL  | Purpose                    |
| ------------------------------------------ | ------------- | ---- | -------------------------- |
| `cache:remediation:{article_id}:{user_id}` | String (JSON) | 24h  | Cached remediation         |
| `cache:scores:{article_id}:{user_id}`      | String (JSON) | 1h   | Cached scores              |
| `ratelimit:login:{ip}`                     | Counter       | 15m  | Login rate limiting        |
| `ratelimit:api:{user_id}`                  | Counter       | 1m   | API rate limiting          |
| `lockout:{user_id}`                        | Flag          | 900s | Account lockout            |
| `circuit_breaker:{service}`                | String        | 5m   | External API circuit state |
| `dramatiq:*`                               | Various       | —    | Task broker queues         |

---

## 9. Workflows / Business Flows / System Flows

### 9.1 Authentication Flow

**Trigger:** User submits login credentials.

**Steps:**

1. Client `POST /api/v1/auth/login` with `{email, password}`
2. Backend checks Redis rate limit (`ratelimit:login:{ip}`); rejects with 429 if exceeded
3. Backend checks Redis account lockout (`lockout:{user_id}`); rejects with 423 if locked
4. Backend verifies password against bcrypt hash in `users` table
5. On failure: increment rate counter, increment failed attempts; return generic 401
6. On success: generate access token (JWT, 15-min), generate refresh token (JWT, 7-day)
7. Hash refresh token (SHA-256), store in `refresh_tokens` table
8. Set HttpOnly cookie (refresh token), set readable cookie (CSRF token)
9. Return `{access_token, token_type, expires_in, user}` in response body
10. Frontend stores access token in `localStorage` key `aitip_access_token`
11. Frontend fetches `GET /auth/me` to populate Zustand auth store

**Refresh Flow:**

1. On 401, frontend reads CSRF cookie → `POST /auth/refresh` with `X-CSRF-Token` header
2. Backend validates CSRF (cookie == header), decodes refresh JWT, looks up token hash in DB
3. If token valid and not revoked: revoke old token, issue new pair, return 200
4. If token already revoked (theft detection): revoke ALL user tokens, return 401 (force re-login)
5. Frontend retries original request with new access token; single-flight deduplication prevents concurrent refresh storms

**Security Controls:** Rate limiting, account lockout, CSRF protection, refresh token rotation with theft detection, generic error messages (no user enumeration).

### 9.2 Architecture Upload and Profiling Flow

**Trigger:** Analyst uploads a PDF/DOCX/TXT architecture document.

**Steps:**

1. Client `POST /api/v1/architecture/upload` with multipart file
2. Backend validates: magic-byte MIME check, size ≤ 20 MB, extension whitelist
3. File renamed to UUID (prevent path traversal), saved to `uploads/{user_id}/{uuid}.{ext}`
4. SHA-256 hash computed for deduplication; `architecture_documents` row created with status=`uploaded`
5. Dramatiq actor `process_architecture_document` dispatched (Redis-locked, 30-min time limit)
6. **Stage 1 — Text Extraction:** PyMuPDF for PDF, python-docx for DOCX, UTF-8 for TXT → `raw_text` stored
7. **Stage 2 — Document Classification:** Qwen3-4B classifies document type and confidence
8. **Stage 3 — LLM Profile Extraction:** Qwen3-4B with few-shot JSON prompt extracts structured `ArchitectureProfile` (zones, assets, services). 5 retries with regex fallback JSON parser. On success: profile stored as JSONB; zones/assets/services normalized into relational tables
9. **Stage 4 — Semantic Chunking:** `RecursiveCharacterTextSplitter` (512 tokens, 64 overlap) with metadata (section, page, index)
10. **Stage 5 — Embedding:** BGE-M3 encodes chunks → 1024-dim vectors; upsert to Qdrant `arch_{user_id}` collection
11. Status transitions: uploaded → extracting → analyzing → embedding → completed (or `completed_partial` if profile extraction failed but embedding succeeded)

**Failure Handling:** Each stage updates status independently. Partial success is tracked. Retry endpoint available. Redis lock prevents concurrent processing. Old Qdrant collection deleted on re-upload.

**Side Effects:** Architecture profile availability enables chatbot, scoring, and remediation features.

### 9.3 RAG Chatbot Flow

**Trigger:** Analyst sends a message in a chat session.

**Steps:**

1. Client `POST /api/v1/chat/sessions/{id}/messages` with `{content}`
2. **Architecture Guard:** Verify user has an uploaded architecture document
3. **Topic Policy:** Classify intent; reject off-topic queries
4. **Session Locking:** Prevent concurrent message processing on same session
5. **Idempotency Check:** Verify message hasn't been processed (idempotency key)
6. **Load Context:** Fetch last N turns from `chat_messages` (configurable, default 3 turns)
7. **Query Reformulation (conditional):** If conversation has history, Qwen3-4B reformulates the question to be self-contained (temp 0.1, max 100 tokens)
8. **Query Embedding:** BGE-M3 encodes reformulated query → 1024-dim vector
9. **Hybrid Retrieval:** Dense search (top-24) + lexical search (top-24) from Qdrant `arch_{user_id}` collection
10. **Fusion:** Combine dense and lexical results → top-18
11. **Reranking:** BGE Reranker v2-m3 cross-encoder re-scores top-18 → keep top-8 above threshold
12. **Grounding Validation:** Check if sufficient evidence exists to answer
13. **Prompt Construction:** System prompt + architecture summary + retrieved chunks + conversation history + user question (~4000 token budget)
14. **LLM Generation:** Qwen3-4B via Ollama; SSE streaming tokens to client
15. **Save:** Store user message, assistant response, source references, retrieval trace, performance metrics
16. **Fallback:** If no chunks pass reranking threshold → return "no relevant information found" message

**Security Controls:** Architecture access guard, topic policy, session locking, idempotency, grounding validation.

### 9.4 CTI Ingestion Pipeline Flow

**Trigger:** APScheduler dispatches `run_cti_due_sources` at configured intervals (RSS: 60 min, KEV: 360 min, EPSS: daily 02:00 UTC).

**Stage 1 — Fetch:**

1. Select eligible sources (active, due by schedule, not circuit-broken, not locked)
2. Create `ingestion_job` record
3. Fetch RSS feed (feedparser) or API payload (httpx)
4. Canonicalize URL (remove tracking params, normalize)
5. Validate response (non-empty, not captcha/login page, editorial plausibility)
6. Pre-deduplication check (canonical URL, source item ID)
7. Build standardized raw artifact → persist in `cti_raw_artifacts`
8. Create `cti_articles` record (status=`raw`)
9. Dispatch to Stage 2 via Dramatiq

**Stage 2 — Clean:**

1. Load raw content
2. Detect content kind (HTML article, RSS summary, API body)
3. Extract editorial body (Trafilatura → readability-lxml → DOM fallback)
4. Normalize text (Unicode, whitespace, paragraph structure)
5. Detect language (reject non-English for MVP)
6. Compute quality signals (word count, paragraph count, truncation, CTI keyword density)
7. Compute canonical SHA-256 content hash (post-clean deduplication)
8. Decide usability (usable / degraded / rejected)
9. Persist cleaned content; dispatch to Stage 3

**Stage 3 — Extract & Classify:**

1. Regex IOC extraction (10 types with defanging normalization)
2. IOC validation, normalization, per-article deduplication
3. SecureBERT NER (malware, APT groups, tools, products, vendors; confidence ≥ 0.7)
4. mDeBERTa zero-shot classification (9 categories; confidence ≥ 0.5; multi-label)
5. MITRE ATT&CK mapping (evidence-based + keyword fallback with method tracking)
6. Persist IOCs, entities, tags, techniques; dispatch to Stage 4

**Stage 4 — Enrich:**

1. Discover candidate CVEs from article text and IOC extraction
2. Query NVD API (CVSS v3.1, CPE matches) with retry and circuit breaker
3. Query EPSS API (exploitation probability) with provenance tracking
4. Check CISA KEV catalog (active exploitation flag)
5. Merge enrichment results into `cves` table (upsert)
6. Link via `article_cves` junction; dispatch to Stage 5

**Stage 5 — Embed:**

1. Prepare article text for embedding (title + cleaned content)
2. BGE-M3 encode → 1024-dim vector
3. Upsert into Qdrant `cti_articles` collection with metadata payload
4. Mark article status as `embedded`

**Error Isolation:** Each stage handles failures independently. Circuit breakers protect external API calls. Source-level health tracking prevents repeated failures from blocking the pipeline.

### 9.5 Scoring Flow

**Trigger:** Score requested via `GET /api/v1/scoring/scores/{article_id}` or admin-triggered recalculation.

**Steps:**

1. Load enriched article (CVEs, IOCs, ATT&CK techniques, entities)
2. Load user's architecture profile (zones, assets, services, CPEs)
3. **Relevance Score (0–100):** Product match (25), service match (15), zone match (15), ATT&CK TTP match (10), semantic similarity (15), critical asset match (20)
4. **Risk Score (0–100):** KEV listed (25), EPSS high (20), source trust (15), active exploitation (15), IOC richness (10), asset criticality (15)
5. **Missing Data Normalization:** Scale scores proportionally when components are unevaluable
6. **Severity Classification:** max(relevance, risk) → LOW (0–39), MEDIUM (40–69), HIGH (70–84), CRITICAL (85–100)
7. **Architecture Matching:** Record individual asset matches with match type and confidence
8. **Template Explanation:** Deterministic string interpolation of component scores
9. Persist to `threat_scores` and `architecture_matches` tables

### 9.6 Remediation Flow

**Trigger:** Remediation requested via `GET /api/v1/remediations/{article_id}`.

**Current implementation:** Deterministic template-based generation (not LLM) from article evidence (CVEs, IOCs, tags, matched assets). Generates structured markdown with framework references. Confidence scoring flags quality issues (`llm_unavailable`, `low_confidence`, `short_content`).

**Designed but not implemented:** Qwen3-4B generation with evidence prompt, 4-section output, Redis caching, and post-generation quality assessment.

### 9.7 Ticket Automation Flow

**Designed but not implemented.** Per documentation:

1. Scoring engine detects HIGH/CRITICAL severity → triggers ticket creation
2. Idempotency check (article + user + provider UNIQUE)
3. LLM drafts card description (Qwen3-4B, max 512 tokens)
4. Trello card created via API (encrypted credentials)
5. Bidirectional sync every 15 minutes

**Current state:** Backend router exists as stub. Frontend `TicketsPage` and `CreateTicketDialog` UI exist. Database tables (`tickets`, `integration_configs`) are defined and migrated. No actual Trello API integration code or auto-creation logic.

---

## 10. Implementation Analysis

### 10.1 Implemented Features

| Feature                                    | Quality     | Notes                                                                                                                                                                                                                                                                                        |
| ------------------------------------------ | ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **JWT Authentication + RBAC**              | High        | Full implementation with rate limiting, lockout, CSRF, theft detection, token rotation. Cookie and header security properly configured.                                                                                                                                                      |
| **User Management (Admin)**                | High        | CRUD + bulk delete + role modification. Self-delete prevention. Frontend with data table, bulk selection.                                                                                                                                                                                    |
| **Architecture Upload + Profiling**        | High        | Multi-stage Dramatiq pipeline with progress tracking, retry, partial success handling. LLM extraction with 5-retry fallback JSON parser. Redis lock prevents concurrent processing.                                                                                                          |
| **RAG Chatbot**                            | Very High   | Sophisticated implementation: hybrid retrieval (dense + lexical + fusion), cross-encoder reranking, grounding validation, topic policy, intent classification, session locking, idempotency. SSE streaming with source attribution. Model warmup at startup. Health and telemetry endpoints. |
| **CTI Pipeline (5 stages)**                | Very High   | Best-engineered module. Raw artifact preservation, URL canonicalization, multi-fallback content extraction, content quality scoring, 3-layer dedup, circuit breakers, source health tracking, provenance JSONB, evidence-based ATT&CK mapping.                                               |
| **IOC Extraction**                         | High        | 10 types with defanging, whitelisting, context extraction. SecureBERT NER enhancement. mDeBERTa classification.                                                                                                                                                                              |
| **IOC Explorer (Frontend)**                | High        | Full-featured: command bar search, filterable table, entity view, investigation panel, keyboard navigation, export                                                                                                                                                                           |
| **CTI Article Browser (Frontend)**         | High        | Paginated list with severity badges, category filters, date range, search. Detail page with full breakdown.                                                                                                                                                                                  |
| **Scoring Engine**                         | Implemented | Database models and service exist. API endpoints work. Distribution statistics available.                                                                                                                                                                                                    |
| **Remediation Generation**                 | Implemented | Deterministic approach works. Quality flags and confidence scoring present. Edit and regenerate supported.                                                                                                                                                                                   |
| **Architecture Profile Viewer (Frontend)** | High        | Processing status with progress bar, zone/asset visualization, profile summary cards, failure state with retry                                                                                                                                                                               |
| **Role-Segregated Dashboards**             | Implemented | Three dashboard variants (admin/analyst/viewer) with role-appropriate content. Sidebar dynamically adapts.                                                                                                                                                                                   |
| **Document Builder (Frontend)**            | Implemented | Session-based Q&A wizard for structured architecture document creation. Not documented; backend module status unknown.                                                                                                                                                                       |
| **Health and Readiness Endpoints**         | Implemented | Checks Redis, PostgreSQL, Qdrant, Ollama connectivity                                                                                                                                                                                                                                        |

### 10.2 Partially Implemented Features

| Feature                                            | Gap                                                                                                                    | Impact                                                                                          |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| **Dashboard Statistics**                           | Frontend hooks return hardcoded zeros. Backend lacks a stats aggregation endpoint.                                     | Dashboard home page shows no real data.                                                         |
| **Scoring ↔ Architecture Re-upload Orchestration** | Recalculation endpoint exists but not auto-triggered on architecture re-upload.                                        | New architecture doesn't automatically update threat scores.                                    |
| **Remediation (LLM-based)**                        | Current generation is deterministic; documentation specifies Qwen3-4B. Quality of output is lower than designed.       | Remediations lack the natural language quality and framework-specific depth described in specs. |
| **Ticket Status Management**                       | Frontend UI exists with status tracking. Backend endpoint for status update defined. No actual Trello API integration. | Users see ticket UI but cannot create or sync tickets with Trello.                              |
| **Pipeline Monitor (Admin)**                       | Frontend component polls CTI source health. Reprocessing mutation returns a stub message.                              | Admin can view pipeline health but cannot trigger reprocessing of failed articles.              |

### 10.3 Missing Features

| Feature                              | Documentation Status                                                 | Codebase Evidence                                                                                 |
| ------------------------------------ | -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| **Ticket Auto-Creation (Trello)**    | Extensively documented (5 pages)                                     | Backend actor is a placeholder stub. No Trello API integration code.                              |
| **Bidirectional Trello Sync**        | Documented with 15-min interval                                      | Not implemented. No scheduler job for sync.                                                       |
| **LLM Ticket Draft**                 | Documented with prompt template                                      | Not implemented.                                                                                  |
| **LLM Threat Summaries**             | Documented as part of remediation pipeline                           | Article summary endpoint exists but generation logic defers to deterministic approach.            |
| **Dashboard Statistics Aggregation** | Not explicitly documented as a separate backend endpoint             | No dedicated stats endpoint (frontend stubs show expected shape).                                 |
| **Data Retention Cleanup Jobs**      | Documented with retention periods (12m articles, 90d chat, 6m audit) | No cleanup cron job or actor implemented.                                                         |
| **IOC Export as CSV**                | Documented; frontend hook exists                                     | Backend endpoint exists (`GET /iocs/export` up to 20k) — functional but CSV format not confirmed. |
| **Profile Update Endpoint**          | Frontend expects `PATCH /auth/me` or similar                         | `useUpdateProfile` mutation throws 405 (not implemented). Backend doesn't expose profile update.  |

### 10.4 Code Quality Observations

**Strengths:**

- **Consistent vertical-slice structure**: Every feature follows the same `models/`, `services/`, `routes/`, `schemas/` organization. Barrel exports via `__init__.py` (backend) and `index.ts` (frontend). This is textbook clean architecture.
- **Type safety**: Full Pydantic v2 on backend; comprehensive TypeScript interfaces on frontend matching API contracts.
- **Error handling taxonomy**: Custom exception hierarchy (`AuthenticationError`, `ApiClientError`) with structured JSON error middleware.
- **Configuration management**: 134+ settings in a single Pydantic `BaseSettings` class with `.env` support. Every threshold, interval, model parameter, and feature flag is configurable without code changes.
- **Provenance tracking**: CTI pipeline stores JSONB provenance data for NVD, EPSS, KEV enrichments and ATT&CK mapping methods. This enables future auditability and data lineage.
- **Chatbot engineering**: Idempotency keys, session locking, grounding validation, topic policy, and telemetry go well beyond typical RAG implementations.

**Weaknesses:**

- **Dead code**: `components/login-form.tsx` is a leftover shadcn scaffold referencing "Acme Inc." that should be removed.
- **Inconsistent bulk operations**: Frontend performs N+1 sequential API calls for bulk source updates/deletes because backend lacks batch endpoints.
- **Stub modules**: Scoring, remediation, and tickets in the backend have placeholder Dramatiq actors that do nothing, creating a false impression of completeness.
- **Mixed auth libraries**: Both `python-jose` and `PyJWT` are in requirements — only PyJWT is used in `security.py`. `python-jose` is dead weight.

### 10.5 Maintainability Observations

- **Migration discipline**: 10 Alembic migrations follow a clear progression from schema init through feature additions. Named convention `{hash}_{descriptive_name}.py`.
- **Feature isolation**: Adding a new feature requires creating a new slice directory with its own models/services/routes — no modifications to existing slices. New router is wired in `slices/__init__.py`.
- **Settings centralization**: All tunables in one configuration class. No magic numbers in business logic files.
- **Logging**: structlog configured for structured JSON output — machine-parseable for production log aggregation.

### 10.6 Reusability / Modularity Observations

- **Shared infrastructure**: Redis client, Qdrant client, and database session factories are singletons in `core/infrastructure/`. All slices consume them via dependency injection.
- **Generic data table**: `shared/ui/data-table/DataTable.tsx` is a reusable paginated table used across IOCs, users, and threats.
- **Consistent API patterns**: All list endpoints follow the same pagination/filter convention. All mutations follow the same error handling pattern.
- **Feature-complete frontend modules**: Each feature module exports its types, hooks, API functions, and UI components via barrel `index.ts` — ready for independent testing or extraction.

---

## 11. API / Interfaces

### 11.1 Endpoint Summary

The backend exposes **~45 REST endpoints** across 8 domain routers under the `/api/v1/` prefix, plus 2 health endpoints at the root level.

| Domain       | Prefix                     | Endpoints | Auth Level                                                      |
| ------------ | -------------------------- | --------- | --------------------------------------------------------------- |
| Auth         | `/api/v1/auth`             | 9         | Public (register/login), Bearer (rest), Admin (user management) |
| Architecture | `/api/v1/architecture`     | 6         | Bearer (Analyst+)                                               |
| Chatbot      | `/api/v1/chat`             | 7         | Bearer (Admin/Analyst)                                          |
| CTI          | `/api/v1/cti`              | 10        | Admin (source management, ingestion), Viewer+ (articles)        |
| IOC          | `/api/v1/iocs`             | 6         | Viewer+                                                         |
| Scoring      | `/api/v1/scoring`          | 4         | Viewer+ (read), Admin (recalculate)                             |
| Remediation  | `/api/v1/remediations`     | 4         | Viewer+ (read), Analyst+ (generate/edit)                        |
| Tickets      | `/api/v1/tickets`          | 0 (stub)  | —                                                               |
| Health       | `/health`, `/health/ready` | 2         | Public                                                          |

### 11.2 Key API Patterns

**Pagination:** List endpoints accept `page` and `per_page` (or `page_size`) query parameters and return paginated response envelopes with items, total count, and page metadata.

**Filtering:** Extensive query parameter support. CTI articles: severity, category, source, date range, status, search text. IOCs: 15+ filter parameters including type, value search, article, confidence range, whitelisting status, date range.

**Error Responses:** Consistent JSON structure `{"detail": "message"}` or `{"message": "message"}` with appropriate HTTP status codes. Global exception middleware catches unhandled errors and returns structured 500 responses with request IDs.

**Authentication:** Bearer token via `Authorization` header for standard endpoints. HttpOnly cookie + CSRF header for token refresh. Cookie-based credentials included on all frontend requests (`credentials: "include"`).

### 11.3 SSE Streaming (Chatbot)

The chatbot `POST /sessions/{id}/messages` endpoint returns a `StreamingResponse` with SSE events:

- `event: token` — individual generated tokens
- `event: sources` — array of source chunk references (section, page, score)
- `event: done` — completion signal with token/latency metrics
- `event: error` — error details

Frontend implements a custom `ReadableStream` parser (not native `EventSource`) to support POST requests with authorization headers.

### 11.4 API Versioning

All endpoints are under `/api/v1/`. No formal versioning strategy is documented for future breaking changes, but the URL-based prefix provides a natural extension point.

### 11.5 API Documentation

FastAPI generates automatic OpenAPI documentation at `/docs` (Swagger UI) and `/redoc`. Pydantic v2 schemas ensure request/response models are accurately documented.

---

## 12. Security Analysis

### 12.1 Authentication

| Control                  | Implementation                                                  | Assessment                                                                                  |
| ------------------------ | --------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Password hashing         | Bcrypt via passlib, configurable cost factor                    | **Strong** — industry standard                                                              |
| JWT tokens               | HS256 with configurable secret, 15-min access / 7-day refresh   | **Adequate** — HS256 is appropriate for single-issuer architectures                         |
| Token storage (frontend) | Access token in localStorage                                    | **Acceptable risk for MVP** — XSS could expose tokens; HttpOnly cookie would be more secure |
| Refresh tokens           | HttpOnly cookie, SHA-256 hashed in DB, single-use with rotation | **Strong** — best-practice rotation with theft detection                                    |

### 12.2 Authorization

| Control                | Implementation                                                         | Assessment                                                            |
| ---------------------- | ---------------------------------------------------------------------- | --------------------------------------------------------------------- |
| RBAC model             | Three roles (admin/analyst/viewer) with role checked on every endpoint | **Strong** — consistent enforcement                                   |
| Frontend guards        | AuthGuard, GuestGuard, RoleGuard components                            | **Defense in depth** — frontend checks supplement backend enforcement |
| Permission matrix      | Clear per-endpoint role requirements                                   | **Well-defined** — no ambiguity in access control                     |
| Self-delete prevention | Admin cannot delete own account                                        | **Good** — prevents accidental lockout                                |

### 12.3 Input Validation

| Control                   | Implementation                                                   | Assessment                                                    |
| ------------------------- | ---------------------------------------------------------------- | ------------------------------------------------------------- |
| Request validation        | Pydantic v2 schemas on all endpoints                             | **Strong** — type-safe with constraint validation             |
| File upload validation    | Magic-byte MIME check (not extension-based)                      | **Strong** — prevents MIME spoofing                           |
| File size limits          | Configurable max upload size (20 MB default)                     | **Adequate**                                                  |
| Path traversal prevention | UUID rename for uploaded files                                   | **Strong** — original filename never used in filesystem paths |
| SQL injection             | SQLAlchemy ORM (parameterized queries)                           | **Strong** — no raw SQL observed                              |
| XSS                       | React's default escaping + no `dangerouslySetInnerHTML` observed | **Strong**                                                    |

### 12.4 Secrets Management

| Secret               | Handling                                | Assessment                                                  |
| -------------------- | --------------------------------------- | ----------------------------------------------------------- |
| JWT secret key       | Environment variable (`JWT_SECRET_KEY`) | **Adequate for dev** — needs vault/KMS for production       |
| Database credentials | Environment variables via `.env`        | **Adequate for dev**                                        |
| Trello API keys      | Fernet-encrypted at rest in PostgreSQL  | **Strong** — keys decrypted only in memory during API calls |
| Fernet key           | Environment variable (`FERNET_KEY`)     | **Adequate** — key rotation procedure documented            |

### 12.5 Rate Limiting and Abuse Prevention

| Control             | Implementation                                  | Assessment                             |
| ------------------- | ----------------------------------------------- | -------------------------------------- |
| Login rate limiting | Redis counter: 5 attempts / 15 min per IP       | **Strong**                             |
| Account lockout     | Redis flag: 5 failures → 900s lockout per user  | **Strong**                             |
| API rate limiting   | Redis counter per user (configured in settings) | **Configured** — 1-min window per user |
| CSRF protection     | Double-submit cookie pattern on refresh/logout  | **Strong**                             |

### 12.6 Security Strengths

- Refresh token rotation with automatic revocation on reuse (theft detection) is a mature security pattern
- Magic-byte file validation prevents MIME type spoofing attacks
- UUID file renaming eliminates path traversal vectors
- Fernet encryption for stored credentials at rest is appropriate for the threat model
- Rate limiting and lockout protect against brute-force attacks
- CSRF protection on stateful operations (refresh, logout)
- Structured error responses avoid leaking internal state

### 12.7 Security Weaknesses and Risks

| Risk                                             | Severity | Details                                                                                                                                    |
| ------------------------------------------------ | -------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Access token in localStorage                     | Medium   | Vulnerable to XSS. Consider migration to HttpOnly cookie for access tokens in production.                                                  |
| HS256 JWT algorithm                              | Low      | Shared secret. RS256 (asymmetric) would allow token verification without exposing signing key. Acceptable for single-service architecture. |
| No API key rotation automation                   | Low      | Fernet key rotation documented but manual. Automated rotation would reduce exposure window.                                                |
| No request body size limit on non-file endpoints | Low      | FastAPI defaults may allow large payloads. Should set explicit body size limits.                                                           |
| CORS allows configurable origins                 | Info     | `cors_allow_origins` from settings. Must be restricted to exact frontend origin in production (no wildcards).                              |

---

## 13. Performance, Scalability, and Reliability

### 13.1 Caching

| Layer                    | Implementation         | TTL       | Coverage                   |
| ------------------------ | ---------------------- | --------- | -------------------------- |
| Redis remediation cache  | Configured in settings | 24h       | Remediation responses      |
| Redis score cache        | Configured in settings | 1h        | Threat scores              |
| React Query client cache | Per-hook stale times   | 30s–10min | All frontend API responses |

### 13.2 Async Processing

- **Dramatiq workers**: 5 queues across 9 actors handling compute-heavy tasks (LLM inference, embedding, feed fetching, content cleaning, NER/classification)
- **Worker configuration**: 2 processes × 4 threads (Docker Compose default); horizontally scalable by adding instances
- **APScheduler**: Separate process managing 5 scheduled jobs (RSS dispatch, KEV dispatch, EPSS dispatch, EPSS refresh, heartbeat)
- **SSE streaming**: Non-blocking token delivery for chatbot responses through FastAPI StreamingResponse

### 13.3 Database Efficiency

- **Comprehensive indexing**: 30+ indexes defined with clear query justifications (paginated lists, filtered searches, join acceleration, partial indexes for active-only queries)
- ** JSONB columns**: Used strategically for flexible schemas (profile_json, score_breakdown, provenance, sources_json) where structure varies or full relational normalization would be excessive
- **Connection pooling**: Both sync (psycopg) and async (asyncpg) session factories
- **Partial indexes**: `refresh_tokens(expires_at) WHERE revoked = FALSE` and `cti_raw_artifacts(source_id, source_item_id)` reduce index size

### 13.4 Scalability Considerations

| Component      | Current                 | Scalability Path                                    |
| -------------- | ----------------------- | --------------------------------------------------- |
| **API server** | Single Uvicorn instance | Multiple instances behind load balancer (stateless) |
| **Workers**    | 2 processes × 4 threads | Add more container instances per queue              |
| **PostgreSQL** | Single instance         | Read replicas for query-heavy endpoints             |
| **Qdrant**     | Single node             | Qdrant clustering for larger vector volumes         |
| **Redis**      | Single instance         | Redis Sentinel/Cluster for HA                       |
| **Frontend**   | Static deployment       | CDN-backed (Next.js can export static)              |

### 13.5 Bottlenecks

| Bottleneck                    | Component          | Mitigation                                                         |
| ----------------------------- | ------------------ | ------------------------------------------------------------------ |
| LLM inference latency         | Ollama (Qwen3-4B)  | Single GPU limits concurrent generation; model scheduling required |
| Embedding throughput          | BGE-M3 in-process  | Batch embedding where possible; warmup at startup                  |
| NVD API rate limits           | External API       | Circuit breaker + exponential backoff; batch CVE queries           |
| N +1 frontend bulk operations | Frontend → Backend | Backend needs batch endpoints for sources/users                    |

### 13.6 Reliability Patterns

| Pattern                  | Implementation                                                                                                                                        |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Circuit breakers**     | Redis-backed state machine for external APIs (NVD, EPSS, KEV, Trello) with configurable failure threshold and cooldown                                |
| **Idempotency**          | UNIQUE constraints on key tables; chatbot idempotency keys; CTI dedup before processing                                                               |
| **Graceful degradation** | NER failure → regex-only IOCs; classifier failure → "Other" category; LLM failure → deterministic templates; Qdrant failure → explicit error messages |
| **Health checks**        | Container-level (Redis ping, pg_isready) and application-level (all dependencies checked)                                                             |
| **Retry with backoff**   | LLM JSON extraction (5 retries); external API calls (configurable retries with exponential backoff)                                                   |
| **Lock management**      | Redis locks for architecture processing (prevent concurrent runs); session locks for chatbot messages                                                 |

---

## 14. DevOps / Deployment / Environments

### 14.1 Local Development

- **Backend**: Python 3.13 virtualenv with `requirements.txt`; Uvicorn for API server
- **Frontend**: Node.js with `npm run dev` (Next.js dev server)
- **Infrastructure**: Docker Compose providing PostgreSQL 16, Redis 7, Qdrant, pgAdmin
- **LLM**: Ollama running locally with `qwen3:4b-instruct` model pulled
- **Workers**: Dramatiq workers via `dramatiq app.tasks --processes 2 --threads 4`
- **Scheduler**: `python -m app.scheduler` as separate process

### 14.2 Docker Compose Configuration

**Platform:** `nids-platform` network bridge

| Service             | Type                                     | Health Check         |
| ------------------- | ---------------------------------------- | -------------------- |
| `postgres`          | PostgreSQL 16 (env-configured)           | `pg_isready`         |
| `redis`             | Redis 7 (appendonly)                     | `redis-cli ping`     |
| `qdrant`            | Qdrant (HTTP + gRPC ports)               | —                    |
| `pgadmin`           | PostgreSQL admin UI                      | —                    |
| `backend-worker`    | Dramatiq workers (built from Dockerfile) | Python health module |
| `backend-scheduler` | APScheduler (built from Dockerfile)      | Python health module |

**Notable:** The FastAPI API server is **not included in Docker Compose** — it is presumably run separately via `uvicorn` during development. This is a deployment gap for staging/production.

### 14.3 Dockerfile

- **Base image**: `python:3.13-slim`
- **System dependencies**: `libmagic1` (MIME detection), `build-essential` (compilation)
- **Python dependencies**: Installed from `requirements.txt` with pip
- **Default command**: `dramatiq app.tasks --processes 2 --threads 4` (worker mode)
- **No multi-stage build**: Single stage; image includes build tools in production image

### 14.4 Database Migrations

10 Alembic migrations tracked in version control, following a disciplined progression:

1. `0d458ecede77` — Full initial schema (all base tables)
2. `7cc4516040e8` — Add `last_login_at` to users
3. `9b5e28d6c5f1` — Add `completed_partial` to architecture status
4. `bc680c5d9d66` — CTI Stage 2 clean fields
5. `be3e2c080d[:` — CTI source API subtype contract
6. `dee88ef52986` — CTI Stage 1 raw artifacts table+canonical URL
7. `f1d3e7c4b2a1` — CTI Stage 3 extract schema contracts
8. `a4f9c2d1e7b6` — CTI Stage 4 CVE provenance fields
9. `a97afe8bf48a` — Architecture observability fields
10. `c9[:f6+` — Chatbot runs and message status

### 14.5 Configuration Management

- All settings sourced from `.env` file via Pydantic `BaseSettings`
- 134+ configuration parameters covering every service, threshold, and feature flag
- No hardcoded secrets, URLs, or environment-specific values in source code
- Docker Compose uses `${VARIABLE}` substitution for images and ports

### 14.6 Observability

| Aspect              | Status                                                                            |
| ------------------- | --------------------------------------------------------------------------------- |
| Structured logging  | **Implemented** — structlog with JSON output                                      |
| Request ID tracking | **Implemented** — `request_id` in exception middleware and audit logs             |
| Application metrics | **Partially Implemented** — chatbot telemetry endpoint; no Prometheus/Grafana     |
| Distributed tracing | **Missing** — no OpenTelemetry or Jaeger integration                              |
| LLM observability   | **Implemented** — `llm_generations` table tracking model, tokens, latency, status |
| Pipeline monitoring | **Implemented** — `ingestion_jobs` table with per-stage counters                  |

### 14.7 Testing

| Layer                     | Status                                                                            |
| ------------------------- | --------------------------------------------------------------------------------- |
| Backend unit tests        | **Configured** — pytest with asyncio support; no test files observed in workspace |
| Backend integration tests | **Not observed**                                                                  |
| Frontend tests            | **Not present** — no test files, no testing dependencies in package.json          |
| E2E tests                 | **Explicitly deferred** — documented as out-of-scope for MVP                      |

### 14.8 Deployment Risks

- No CI/CD pipeline observed (no GitHub Actions, Jenkins, or similar)
- FastAPI server not containerized in Docker Compose (only workers and scheduler)
- No multi-stage Dockerfile (production image includes build-essential)
- No SSL/TLS configuration for inter-service communication
- No database backup automation
- No secrets management beyond environment variables

---

## 15. Technical Risks and Weak Points

| #   | Risk                                         | Affected Area    | Severity   | Impact                                                                                        | Probable Cause                                            | Recommended Action                                                                                            |
| --- | -------------------------------------------- | ---------------- | ---------- | --------------------------------------------------------------------------------------------- | --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| 1   | Ticket automation entirely missing           | Tickets module   | **High**   | Core documented feature non-functional; no Trello integration despite extensive specification | Deferred during development; time constraints             | Implement Trello API integration, auto-creation actor, and sync scheduler                                     |
| 2   | Dashboard shows no real data                 | Dashboard        | **High**   | Primary landing page appears broken; hardcoded zeros undermine credibility                    | No backend stats aggregation endpoint                     | Build `GET /dashboard/stats` and `GET /dashboard/distribution` endpoints                                      |
| 3   | No automated tests                           | Entire codebase  | **High**   | Regression risk on any change; no safety net for refactoring                                  | MVP time pressure; testing infrastructure not prioritized | Add unit tests for scoring engine, auth flow, IOC extraction; add component tests for critical frontend flows |
| 4   | Access token in localStorage                 | Security         | **Medium** | Vulnerable to XSS attacks; attacker could steal tokens                                        | Simpler implementation choice                             | Migrate to HttpOnly cookie for access tokens or implement BFF pattern                                         |
| 5   | No CI/CD pipeline                            | DevOps           | **Medium** | Manual deployment prone to error; no automated quality gates                                  | Not yet built                                             | Implement GitHub Actions: lint, test, build, deploy                                                           |
| 6   | FastAPI server not in Docker Compose         | Deployment       | **Medium** | Incomplete containerization; inconsistent dev/prod parity                                     | Possibly run locally during development                   | Add `backend-api` service to Docker Compose                                                                   |
| 7   | Redis no maxmemory policy                    | Infrastructure   | **Medium** | Memory exhaustion could crash Redis under load                                                | Default config used without tuning                        | Set `maxmemory` and `maxmemory-policy allkeys-lru`                                                            |
| 8   | Dead dependencies in requirements            | Codebase hygiene | **Low**    | `python-jose` unused; increases attack surface and confusion                                  | Legacy dependency not cleaned up                          | Remove `python-jose` from requirements.txt                                                                    |
| 9   | N+1 bulk operations (frontend)               | Performance      | **Low**    | Sequential API calls for bulk source/user operations; slow with many items                    | Backend lacks batch endpoints                             | Add batch PATCH/DELETE endpoints for sources and users                                                        |
| 10  | No data retention cleanup                    | Data management  | **Low**    | Tables grow indefinitely; storage costs increase; query performance degrades                  | Not implemented yet                                       | Add scheduled cleanup actors for expired data                                                                 |
| 11  | Document Builder undocumented                | Feature clarity  | **Low**    | Complete frontend module with no documentation or clear backend contract                      | New feature added without spec                            | Document purpose, API contract, and integration plan                                                          |
| 12  | Remediation LLM vs. deterministic divergence | Feature quality  | **Medium** | Remediation output quality lower than designed spec; no framework-specific LLM reasoning      | LLM integration for remediation not completed             | Complete Qwen3-4B integration for remediation generation                                                      |
| 13  | Single-point GPU for LLM                     | Scalability      | **Medium** | Concurrent LLM requests queue behind single GPU                                               | Hardware constraint                                       | Implement request queuing with timeout; document hardware requirements                                        |
| 14  | No SSL/TLS between services                  | Security         | **Medium** | Inter-service traffic unencrypted                                                             | Dev environment assumption                                | Add TLS termination for production deployment                                                                 |

---

## 16. Recommendations

### 16.1 Immediate Priorities

1. **Implement dashboard statistics endpoint** — Build `GET /api/v1/dashboard/stats` that aggregates article counts by severity, open ticket counts, and architecture status. Replace hardcoded zeros in frontend hooks. This is the first thing any reviewer or user sees.

2. **Implement ticket auto-creation** — The ticket module has full database schema, frontend UI, and extensive documentation. Implementing the Trello API integration actor and wiring it to the-- scoring engine output would complete a core documented feature.

3. **Remove dead зависимости** — Delete `python-jose` from `requirements.txt` and `components/login-form.tsx` from the frontend.

4. **Add the FastAPI server to Docker Compose** — Add a `backend-api` service running Uvicorn. This ensures complete dev/staging parity and simplifies onboarding.

### 16.2 Short-Term referendum Improvements

1. **Add unit tests for core logic** — Prioritize: scoring engine (deterministic, easily testable), IOC regex extraction (pattern matching), auth flows (token generation/validation), and CTI dedup logic. These are the highest-value tests per effort invested.

2. **Complete LLM-based remediation** — Replace or augment the deterministic remediation generator with the documented Qwen3-4B prompt-based approach. The infrastructure (Ollama client, LLM generation audit table, Redis caching) already exists.

3. **Add batch API endpoints** — Create `PATCH /api/v1/cti/sources

/batch`and`POST /api/v1/auth/users/bulk-update` to eliminate N+1 frontend loops.

4. **Configure Redis memory limits** — Set `maxmemory 256mb` and `maxmemory-policy allkeys-lru` in Redis configuration or Docker Compose command.

### 16.3 Medium-Term Improvements

1. **Set up CI/CD pipeline** — GitHub Actions workflow: lint (ruff + ESLint), type check (mypy + tsc), unit tests (pytest + vitest), build Docker images, deploy to staging. This blocks production readiness.

2. **Migrate access token to HttpOnly cookie** — Implement Backend-For-Frontend (BFF) pattern or store access tokens in HttpOnly cookies with CSRF protection. Reduces XSS attack surface.

3. **Add OpenTelemetry instrumentation** — Distributed tracing across API → workers → external services. Integrate with Jaeger or similar for debugging production issues.

4. **Implement data retention cleanup** — Add scheduled Dramatiq actors that purge CTI articles older than 12 months, chat messages older than 90 days, and audit logs older than 6 months as documented.

5. **Document the Document Builder** — Write a feature specification matching the existing frontend implementation. Define backend API contract if backend module is needed.

### 16.4 Production-Readiness Recommendations

1. **SSL/TLS everywhere** — TLS termination at reverse proxy (Nginx/Caddy) for all external traffic; mTLS or private networking for internal services.

2. **Secrets management** — Migrate from `.env` files to HashiCorp Vault, AWS Secrets Manager, or similar. Automate secret rotation.

3. **Database backups** — Automated PostgreSQL pg_dump on schedule with offsite storage. Point-in-time recovery configuration.

4. **Multi-stage Dockerfile** — Separate build and runtime stages to exclude build-essential from production images. Reduces image size and attack surface.

5. **Horizontal worker scaling** — Deploy multiple Dramatiq worker instances with queue-specific specialization (GPU workers for embedding vs. CPU workers for feed fetching).

6. **Monitoring and alerting** — Prometheus metrics scraping, Grafana dashboards for pipeline throughput, LLM latency, error rates. PagerDuty/Slack alerting for health check failures.

7. **Rate limiting on all endpoints** — Extend Redis-based rate limiting beyond login to all API endpoints. Consider per-role limits.

---

## 17. Current Project Maturity

### Classification: **Advanced MVP**

### Justification

| Criterion                                   | Assessment     | Evidence                                                                                                                                                |
| ------------------------------------------- | -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Core functionality works end-to-end**     | Yes, with gaps | CTI pipeline fully functional through 5 stages. Architecture upload → profiling → chatbot works. Scoring produces real results. Auth fully implemented. |
| **Production-grade patterns in use**        | Yes            | Circuit breakers, idempotency, CSRF protection, refresh rotation with theft detection, structured logging, health checks, graceful degradation          |
| **Significant features missing or stubbed** | Yes            | Ticket automation (backend stub), dashboard stats (frontend stub), LLM remediation (deterministic substitute), data retention (not automated)           |
| **No automated testing**                    | Yes            | Zero test files in frontend; pytest configured but no tests in workspace                                                                                |
| **No CI/CD**                                | Yes            | No pipeline configuration files observed                                                                                                                |
| **Infrastructure partially containerized**  | Yes            | Workers and scheduler containerized; API server and frontend not in Docker Compose                                                                      |
| **Documentation quality**                   | Excellent      | 13 documentation files providing thorough specification of every feature, model, schema, and workflow                                                   |
| **Code quality**                            | High           | Consistent architecture, type safety, configuration management, error handling                                                                          |

**Why "Advanced MVP" and not "Pre-Production":** The project demonstrates advanced architectural understanding and implements several production-grade patterns (circuit breakers, idempotency, token rotation, rate limiting). However, the combination of missing ticket automation (a documented core feature), absent testing, no CI/CD, and stub modules prevents a pre-production classification. The gap between documentation completeness and implementation completeness is the defining characteristic of this maturity level.

**What separates this from a basic MVP:** The CTI pipeline implementation (5 stages with raw artifact preservation, provenance tracking, content quality scoring, multi-fallback extraction, and circuit breakers) and the chatbot implementation (hybrid retrieval, reranking, grounding validation, topic policy, session locking, idempotency) are significantly more sophisticated than typical MVP implementations. These modules alone represent production-quality engineering.

---

## 18. Conclusion

### Strengths

- **Architecture-first design**: The vertical-slice architecture, comprehensive configuration management, and clear separation of concerns demonstrate senior-level software design judgment
- **CTI pipeline engineering**: The 5-stage ingestion pipeline with provenance tracking, circuit breakers, content quality scoring, and raw artifact preservation is the most impressive module — it handles the messy realities of web scraping and external API integration with production-grade patterns
- **Chatbot sophistication**: The RAG implementation goes beyond basic vector search with hybrid retrieval, cross-encoder reranking, grounding validation, and topic policy — addressing real problems in production RAG systems
- **Security implementation**: JWT refresh rotation with theft detection, CSRF protection, magic-byte file validation, and Fernet-encrypted credentials demonstrate genuine security awareness
- **Local AI stack**: Running 5 ML models within 6 GB VRAM is a meaningful engineering constraint that was addressed through careful model selection, quantization, and task-specific parameter tuning

### Limitations

- **Ticket automation non-functional**: Extensively documented but not implemented. This is the most visible specification–implementation gap.
- **No testing**: The absence of automated tests is the single largest risk to ongoing development and the most significant gap for any technical review.
- **Dashboard is cosmetic**: The primary user-facing page shows no real data due to missing backend aggregation.
- **Remediation quality below design spec**: Deterministic generation works but lacks the LLM-driven natural language quality and framework-specific reasoning described in documentation.

### Next Steps

1. Wire dashboard statistics to real backend aggregated queries
2. Implement Trello ticket auto-creation and sync
3. Add unit tests for scoring engine, IOC extraction, and auth flows
4. Complete LLM-based remediation generation
5. Set up CI/CD pipeline with automated quality gates
6. Containerize the full stack (API server + frontend) in Docker Compose

The project represents strong technical execution within university constraints. The implemented modules — particularly the CTI pipeline and RAG chatbot — exhibit engineering maturity significantly above the typical academic project level. With the identified gaps addressed, the platform would be a credible pre-production candidate.

---

## 19. Appendix

### A. Glossary

| Term             | Definition                                                                                        |
| ---------------- | ------------------------------------------------------------------------------------------------- |
| **CTI**          | Cyber Threat Intelligence — information about threats to an organization's cybersecurity          |
| **SOC**          | Security Operations Center — team responsible for monitoring and responding to security incidents |
| **IOC**          | Indicator of Compromise — observable artifact (IP, hash, domain) indicating a potential intrusion |
| **CVE**          | Common Vulnerabilities and Exposures — standardized vulnerability identifier                      |
| **CVSS**         | Common Vulnerability Scoring System — numerical severity rating for CVEs                          |
| **EPSS**         | Exploit Prediction Scoring System — probability that a CVE will be exploited in the wild          |
| **KEV**          | Known Exploited Vulnerabilities — CISA catalog of actively exploited CVEs                         |
| **MITRE ATT&CK** | Adversary tactics, techniques, and procedures knowledge base                                      |
| **NVD**          | National Vulnerability Database — US government repository of CVE data                            |
| **RAG**          | Retrieval-Augmented Generation — LLM pattern combining vector search with language generation     |
| **NER**          | Named Entity Recognition — ML task identifying named entities in text                             |
| **SSE**          | Server-Sent Events — HTTP-based unidirectional streaming protocol                                 |
| **RBAC**         | Role-Based Access Control — authorization model based on user roles                               |
| **CSRF**         | Cross-Site Request Forgery — attack forcing authenticated users to submit unintended requests     |
| **CPE**          | Common Platform Enumeration — standardized naming for IT products/versions                        |
| **BGE-M3**       | BAAI General Embedding Model v3 — multilingual embedding model                                    |
| **JWT**          | JSON Web Token — compact token format for claims-based authentication                             |

### B. Requirements ↔ Implementation Mapping

| Requirement ID | Description                       | Status      | Backend Evidence                          | Frontend Evidence               |
| -------------- | --------------------------------- | ----------- | ----------------------------------------- | ------------------------------- |
| FR-AUTH-01     | Email/password registration       | Implemented | `POST /auth/register`                     | `RegisterForm`                  |
| FR-AUTH-02     | JWT login with access + refresh   | Implemented | `POST /auth/login` with cookie helpers    | `useLogin` hook                 |
| FR-AUTH-03     | Token refresh via HttpOnly cookie | Implemented | `POST /auth/refresh` with CSRF validation | `silentRefresh()` in api-client |
| FR-AUTH-04     | Logout revokes refresh token      | Implemented | `POST /auth/logout`                       | `useLogout` hook                |
| FR-AUTH-05     | RBAC on every endpoint            | Implemented | Role dependency injection                 | RoleGuard components            |
| FR-AUTH-06     | Login rate limiting               | Implemented | Redis counter (AuthRateLimiter)           | —                               |
| FR-AUTH-07     | Account lockout                   | Implemented | Redis flag (AuthRateLimiter)              | —                               |
| FR-AUTH-08     | Refresh token theft detection     | Implemented | Revoke-all on reuse                       | —                               |
| FR-AUTH-09     | Admin user management             | Implemented | User CRUD + bulk delete                   | UserManagementPage              |
| FR-ARCH-01     | PDF/DOCX/TXT uploadulator         | Implemented | Multipart upload + python-magic           | UploadDropzone                  |
| FR-ARCH-04     | LLM profile extraction            | Implemented | Qwen pipeline with retries                | ArchitectureProfileView         |
| FR-ARCH-05     | Chunk for embedding               | Implemented | RecursiveCharacterTextSplitter            | —                               |
| FR-ARCH-06     | BGE-M3 → Qdrant embedding         | Implemented | Embedding service                         | —                               |
| FR-ARCH-07     | Processing status tracking        | Implemented | 7-state status enum + progress            | ProcessingStatus component      |

| FR-CHAT
-01 | Architecture required for chat | Implemented | ArchitectureAccessGuard | NoArchitectureGuard |
| FR-CHAT-02 | Multi-turn with 3-turn history | Implemented | Configurable history window | SessionSidebar + MessageList |
| FR-CHAT-06 | SSE streaming | Implemented | StreamingResponse | streamMessage() |
| FR-CHAT-07 | Source attribution | Implemented | sources_json JSONB | SourcesPanel |
| FR-CTI-01 | RSS feed ingestion | Implemented | FeedFetchService + scheduler | — |
| FR-CTI-02 | CISA KEV ingestion | Implemented | ApiFetchService (kev subtype) | — |
| FR-CTI-03 | EPSS score ingestion | Implemented | ApiFetchService (epss subtype) | — |
| FR-CTI-06 | IOC extraction (regex + NER) | Implemented | Stage3ExtractPipelineService | IocResultsTable |
| FR-CTI-07 | mDeBERTa classification | Implemented | Stage3ExtractPipelineService | Category tags on articles |
| FR-CTI-09 | NVD CVE enrichment | Implemented | Stage4EnrichPipelineService | CVE display on ThreatDetailPage |
| FR-CTI-10 | Article embedding → Qdrant | Implemented | Stage5EmbedPipelineService | — |
| FR-SC-01 | Relevance score (0–100) | Implemented | Scoring models + service | ScoreBreakdown on ThreatDetailPage |
| FR-SC-02 | Risk score (0–100) | Implemented | Same | Same |
| FR-SC-03 | Severity derivation | Implemented | Severity enum from max score | Severity badges throughout UI |
| FR-REM-01 | Generate remediation | Implemented | Deterministic (not LLM) | RemediationsPage |
| FR-REM-05 | Analyst edit remediation | Implemented | PATCH endpoint | Edit UI |
| FR-TK-01 | Auto-create Trello card | **Missing** | Stub actor | Frontend UI exists |
| FR-TK-03 | Idempotent creation | Implemented (schema) | UNIQUE constraint | — |
| FR-TK-05 | Bidirectional sync | **Missing** | No sync actor | — |
| FR-TK-07 | Fernet-encrypted API keys | Implemented | integration_configs schema | Settings page |
| FR-UI-01 | Login/Register pages | Implemented | — | Full auth flow |
| FR-UI-02 | Dashboard with stats | **Partial** | No stats endpoint | Components exist; data hardcoded |
| FR-UI-03 | Chatbot with SSE | Implemented | — | Full chat experience |
| FR-UI-04 | Threat Radar | Implemented | — | ThreatsPage with filters |
| FR-UI-06 | IOC Explorer | Implemented | — | IocsPage with command bar |
| FR-UI-07 | Tickets page | **Partial** | Stub backend | UI exists |
| FR-UI-09 | Dark theme | Implemented | — | Consistent dark theme |
| FR-UI-10 | Mobile responsive | Implemented | — | Breakpoint handling + mobile sidebar |

### C. Technology Decision Records

| Decision           | Alternatives Considered           | Chosen                         | Rationale                                                                                |
| ------------------ | --------------------------------- | ------------------------------ | ---------------------------------------------------------------------------------------- |
| LLM Model          | Qwen 7B, Llama 3.1 8B, Mistral 7B | Qwen3-4B (4-bit)               | Fits 6 GB VRAM with headroom for 4 other in-process models                               |
| Task Queue         | Celery, RQ, Huey                  | Dramatiq                       | Simpler API, better exception handling, lighter weight                                   |
| Vector DB          | Chroma, Milvus, Weaviate          | Qdrant                         | Production-grade, good Python SDK, per-user collections, Docker-native                   |
| Frontend Framework | Vite + React, Remix, SvelteKit    | Next.js 16                     | App Router, SSR capabilities, ecosystem maturity                                         |
| UI Library         | Material UI, Ant Design, Chakra   | shadcn/ui + Radix              | Accessible, customizable, no framework lock-in, copy-paste ownership                     |
| State Management   | Redux, Jotai, Context API         | Zustand + React Query          | Zustand for minimal client state; React Query for server state — avoids over-engineering |
| Embedding Model    | OpenAI Embeddings, E5, Instructor | BGE-M3                         | Multilingual, 1024-dim, local inference, strong benchmark performance                    |
| Content Extraction | BeautifulSoup only, Newspaper3k   | Trafilatura + readability-lxml | Multi-fallback provides robust editorial body extraction                                 |
| Auth Tokens        | Opaque tokens, Sessions           | JWT (HS256)                    | Stateless verification, role claims in token, refresh rotation pattern                   |

### D. Codebase Statistics

| Metric                    | Value                                              |
| ------------------------- | -------------------------------------------------- |
| Backend Python files      | ~80+ across 8 slices + core infrastructure         |
| Frontend TypeScript files | ~90+ across 11 feature modules + shared components |
| PostgreSQL tables         | 23                                                 |
| Alembic migrations        | 10                                                 |
| API endpoints             | ~45                                                |
| React Query hooks         | ~30                                                |
| shadcn UI components      | 43                                                 |
| AI/ML models              | 5 (+ regex engine)                                 |
| Docker Compose services   | 6                                                  |
| Configuration parameters  | 134+                                               |
| Qdrant collections        | 2 families                                         |
| Redis key patterns        | 10                                                 |
| Dramatiq actors           | 9                                                  |
| Scheduled jobs            | 5                                                  |
