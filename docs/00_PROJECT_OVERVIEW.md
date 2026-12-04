# AI Threat Intelligence Platform (AI-TIP) — Project Overview

> **Version:** 1.0  
> **Type:** University MVP  
> **Team:** 7 Students  
> **Last Updated:** 2026-03-17

---

## Table of Contents

1. [Vision & Purpose](#1-vision--purpose)
2. [Problem Statement](#2-problem-statement)
3. [Solution Summary](#3-solution-summary)
4. [Target Users & Roles](#4-target-users--roles)
5. [Core Use Cases](#5-core-use-cases)
6. [MVP Scope](#6-mvp-scope)
7. [Technology Stack](#7-technology-stack)
8. [AI/ML Models](#8-aiml-models)
9. [System Architecture](#9-system-architecture)
10. [Development Roadmap](#10-development-roadmap)
11. [Team & Hardware Constraints](#11-team--hardware-constraints)
12. [Design Principles](#12-design-principles)
13. [Documentation Map](#13-documentation-map)

---

## 1. Vision & Purpose

AI-TIP is a **context-aware cybersecurity web platform** that assists SOC (Security Operations Center) analysts in understanding, triaging, and responding to cyber threats. It correlates real-time Cyber Threat Intelligence (CTI) against a **user-specific IT architecture profile** to produce prioritized, architecture-aware threat alerts and remediation guidance.

The platform is designed as a **university-level but development-ready MVP** that demonstrates a strong cybersecurity architecture, AI-assisted threat intelligence workflows, and practical automation. It integrates conceptually with a SOC ecosystem including SIEM (ELK), SOAR (Shuffle), Cortex, MISP, and IRIS.

---

## 2. Problem Statement

Modern SOC teams are overwhelmed with threat data from multiple feeds, advisories, and internal alerts. Analysts lack time to:

- **Correlate** incoming threats against their specific infrastructure
- **Determine** which CVEs or IOCs actually matter to their environment
- **Produce** remediation guidance tied to recognized security standards
- **Escalate** high-severity threats automatically to ticketing systems

Without architecture context, every threat looks equally important — leading to alert fatigue and missed critical vulnerabilities. AI-TIP solves this by building an automated, architecture-aware CTI pipeline that ingests, extracts, correlates, scores, summarizes, and remediates threats in the context of the user's actual IT infrastructure.

---

## 3. Solution Summary

AI-TIP provides an end-to-end threat intelligence workflow:

1. **Upload** an IT architecture document (PDF/DOCX/TXT) describing infrastructure zones, assets, and services
2. **Ingest** CTI from external sources (CISA KEV, EPSS, NVD, RSS security feeds)
3. **Extract** IOCs and cyber entities using regex-first extraction enhanced by NER models
4. **Score** each threat's relevance and risk against the user's architecture using deterministic scoring
5. **Summarize** threats with LLM-generated executive summaries
6. **Remediate** with architecture-specific guidance referencing NIST, CIS, and MITRE standards
7. **Ticket** high/critical threats automatically to Trello
8. **Chat** with a RAG-powered assistant to ask questions about the architecture

---

## 4. Target Users & Roles

| Role        | Description            | Key Permissions                                         |
| ----------- | ---------------------- | ------------------------------------------------------- |
| **Admin**   | Platform administrator | Full access + user management + settings + integrations |
| **Analyst** | Primary SOC user       | Dashboard, chatbot, CTI feed, IOC explorer, tickets     |
| **Viewer**  | Read-only stakeholder  | Dashboard view, threat summaries (no edit/create)       |

---

## 5. Core Use Cases

| #    | Use Case                                                           | Primary Actor |
| ---- | ------------------------------------------------------------------ | ------------- |
| UC-1 | Upload architecture document → system generates structured profile | Analyst       |
| UC-2 | Ask architecture-aware questions via RAG chatbot                   | Analyst       |
| UC-3 | Browse ingested CTI threats with relevance/risk scores             | Analyst       |
| UC-4 | Deep-dive into threat: summary, IOCs, CVEs, MITRE, remediation     | Analyst       |
| UC-5 | Search/filter IOCs across all ingested threats                     | Analyst       |
| UC-6 | Auto-ticket creation for HIGH/CRITICAL threats → Trello            | System        |
| UC-7 | Manually create/manage tickets for any threat                      | Analyst       |
| UC-8 | Configure feeds, manage architecture, integration API keys         | Admin         |

---

## 6. MVP Scope

### Included (MVP)

- ✅ JWT authentication with role-based access (Admin / Analyst / Viewer)
- ✅ PDF/DOCX/TXT architecture upload with LLM-based structured profile extraction
- ✅ RAG chatbot over architecture documents (LangGraph + SSE streaming)
- ✅ CTI ingestion pipeline: CISA KEV + EPSS + NVD + RSS feeds (5-stage Dramatiq pipeline)
- ✅ Regex-first IOC extraction enhanced by SecureBERT 2.0 NER
- ✅ Zero-shot threat classification (mDeBERTa) with MITRE ATT&CK keyword mapping
- ✅ Deterministic relevance + risk scoring (no LLM, pure Python)
- ✅ LLM-generated threat summaries and remediation guidance (NIST/CIS/MITRE)
- ✅ Trello ticket automation for HIGH/CRITICAL threats
- ✅ Dark-themed cybersecurity dashboard (Next.js + shadcn/ui)
- ✅ All AI runs locally — no data sent to external AI APIs

### Deferred (Future Scope)

- ❌ MISP integration (STIX/TAXII import/export)
- ❌ SIEM/SOAR webhooks (Shuffle, ELK — design description only)
- ❌ SSO/MFA, multi-tenant isolation
- ❌ ML-adaptive scoring (model learns from analyst feedback)
- ❌ IOC aging, deduplication, and reputation scoring
- ❌ Image/OCR processing for architecture diagrams
- ❌ Playwright E2E tests (unit + integration only for MVP)

---

## 7. Technology Stack

### Frontend

| Component    | Technology                   | Version |
| ------------ | ---------------------------- | ------- |
| Framework    | Next.js (App Router)         | 16.x    |
| Language     | TypeScript                   | 5.x     |
| Styling      | Tailwind CSS                 | 4.x     |
| UI Library   | shadcn/ui                    | latest  |
| Server State | React Query (TanStack Query) | 5.x     |
| Client State | Zustand                      | 5.x     |
| HTTP Client  | Axios                        | —       |
| Forms        | React Hook Form + Zod        | —       |

### Backend

| Component   | Technology  | Version |
| ----------- | ----------- | ------- |
| Framework   | FastAPI     | 0.115.x |
| Language    | Python      | 3.11+   |
| ORM         | SQLAlchemy  | 2.0.x   |
| Migrations  | Alembic     | 1.13.x  |
| Validation  | Pydantic v2 | 2.x     |
| Task Queue  | Dramatiq    | 1.17.x  |
| Scheduler   | APScheduler | 3.10.x  |
| ASGI Server | Uvicorn     | 0.30.x  |

### Data Layer

| Component     | Technology    | Docker Service |
| ------------- | ------------- | -------------- |
| Relational DB | PostgreSQL 16 | `postgres`     |
| Vector DB     | Qdrant        | `qdrant`       |
| Cache / MQ    | Redis 7       | `redis`        |

### Infrastructure

| Component        | Technology                                   |
| ---------------- | -------------------------------------------- |
| Containerization | Docker + Docker Compose                      |
| OS Target        | Ubuntu 22.04 LTS / WSL2                      |
| Secrets          | `.env` files (dev), encrypted at rest (prod) |
| LLM Serving      | Ollama (local, port 11434)                   |

---

## 8. AI/ML Models

All models run **locally** — no data is sent to external AI APIs.

| Component      | Model                              | Params | Quantization        | Serving                  | VRAM (est.) |
| -------------- | ---------------------------------- | ------ | ------------------- | ------------------------ | ----------- |
| **LLM**        | Qwen3-4B-Instruct                | 4B     | 4-bit GGUF (Q4_K_M) | Ollama (:11434)          | ~2–2.5 GB   |
| **Embeddings** | BAAI/bge-m3                        | ~568M  | FP16                | HuggingFace (in-process) | ~1.2 GB     |
| **Reranker**   | BAAI/bge-reranker-v2-m3            | ~560M  | FP16                | HuggingFace (in-process) | ~1.2 GB     |
| **Cyber NER**  | ehsanaghaei/SecureBERT 2.0             | ~110M  | FP32                | HuggingFace (in-process) | ~0.5 GB     |
| **Zero-Shot**  | MoritzLaurer/mDeBERTa-v3-base-xnli | ~435M  | FP32                | HuggingFace (in-process) | ~1 GB       |

**Total VRAM estimate:** ~6–6.5 GB (fits a GTX 1660 6 GB with careful model scheduling, comfortable on 8 GB+ cards)

### Why Qwen3-4B-Instruct

- **VRAM-efficient:** ~2–2.5 GB at 4-bit — leaves headroom for embedding models running simultaneously
- **Good instruction following** for constrained tasks (JSON extraction, structured summaries, RAG answers)
- **32k context window** — sufficient for all platform tasks with optimized token budgets
- **Fits team hardware** (GTX 1660 6 GB through RTX 3070 Ti 8 GB) without compromising other model loads
- **Ollama native support:** `ollama pull qwen3:4b-instruct`

### LLM Task Allocation

| Task                            | Model               | Temperature | Max Tokens | Prompt Style                 |
| ------------------------------- | ------------------- | ----------- | ---------- | ---------------------------- |
| Chatbot RAG answers             | Qwen3-4B-Instruct | 0.3         | 512        | Few-shot + system rules      |
| Architecture profile extraction | Qwen3-4B-Instruct | 0.2         | 1500       | Few-shot JSON example        |
| Threat summary generation       | Qwen3-4B-Instruct | 0.3         | 768        | Structured evidence input    |
| Remediation generation          | Qwen3-4B-Instruct | 0.3         | 1024       | Structured evidence + 1-shot |
| Ticket draft                    | Qwen3-4B-Instruct | 0.3         | 512        | Few-shot card format         |

### Qwen3-4B vs 7B: Key Adaptations

Using the 4B model instead of the 7B variant requires specific prompt and parameter tuning:

| Parameter                     | 4B Approach                      | Rationale                                |
| ----------------------------- | -------------------------------- | ---------------------------------------- |
| System prompts                | ~200 tokens (concise, directive) | 4B follows shorter instructions better   |
| Chat history                  | 3 turns (6 messages)             | Shorter context improves answer quality  |
| Token budget (chatbot)        | ~4000 total                      | Better quality in shorter context window |
| JSON extraction retries       | 5 attempts                       | 4B more likely to produce malformed JSON |
| JSON parsing                  | Pydantic + regex fallback        | Robust recovery from partial/broken JSON |
| Prompt technique              | Few-shot examples where needed   | 4B benefits significantly from examples  |
| Confidence base (remediation) | 0.4                              | Adjusted for 4B generation quality       |

---

## 9. System Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Next.js 16)                       │
│  Landing │ Login │ Dashboard │ Chatbot │ Radar │ IOC │ Tickets     │
└─────────────────────────┬──────────────────────────────────────────┘
                          │ HTTPS REST + SSE (streaming)
┌─────────────────────────▼──────────────────────────────────────────┐
│                      API GATEWAY (FastAPI)                          │
│                                                                     │
│  ┌──────┐ ┌──────────┐ ┌────────┐ ┌─────┐ ┌─────┐ ┌───────────┐  │
│  │ Auth │ │ Arch     │ │Chatbot │ │ CTI │ │ IOC │ │ Tickets   │  │
│  │      │ │ Upload   │ │ RAG    │ │     │ │     │ │           │  │
│  └──┬───┘ └────┬─────┘ └───┬────┘ └──┬──┘ └──┬──┘ └─────┬─────┘  │
│     │          │            │         │       │          │         │
│  ┌──▼──┐ ┌────▼─────┐ ┌───▼────┐ ┌──▼──────▼──┐  ┌────▼──────┐  │
│  │Score│ │Remediate │ │Dashboard│ │  Settings  │  │   IOC     │  │
│  │     │ │          │ │        │ │            │  │  Explorer │  │
│  └─────┘ └──────────┘ └────────┘ └────────────┘  └───────────┘  │
└─────────────────────────┬──────────────────────────────────────────┘
                          │
┌─────────────────────────▼──────────────────────────────────────────┐
│                   BACKGROUND WORKERS (Dramatiq + Redis)              │
│                                                                     │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────┐ ┌────────────┐ │
│  │ CTI Ingest   │ │ Arch Parse   │ │ Embedding   │ │ LLM Gen    │ │
│  │ Workers      │ │ Worker       │ │ Workers     │ │ Workers    │ │
│  └──────┬───────┘ └──────┬───────┘ └──────┬──────┘ └─────┬──────┘ │
└─────────┼────────────────┼────────────────┼───────────────┼────────┘
          │                │                │               │
    ┌─────▼────┐    ┌──────▼─────┐   ┌──────▼─────┐  ┌─────▼──────┐
    │PostgreSQL│    │  Qdrant    │   │   Redis    │  │  Ollama    │
    │  16      │    │ (Vectors)  │   │ 7 (Cache)  │  │(Qwen 4B)  │
    └──────────┘    └────────────┘   └────────────┘  └────────────┘
          │
    ┌─────▼──────────────────────────────────────────────────────────┐
    │                   EXTERNAL INTEGRATIONS                        │
    │  CISA KEV │ FIRST EPSS │ NVD API │ RSS Feeds │ Trello API     │
    └────────────────────────────────────────────────────────────────┘
```

### Communication Patterns

| From → To             | Protocol       | Purpose                     |
| --------------------- | -------------- | --------------------------- |
| Frontend → Backend    | HTTPS REST     | CRUD operations, queries    |
| Frontend → Backend    | SSE            | Chatbot streaming responses |
| Backend → Dramatiq    | Redis (broker) | Async task dispatch         |
| Dramatiq → PostgreSQL | SQLAlchemy     | Data persistence            |
| Dramatiq → Qdrant     | HTTP REST      | Vector upsert/search        |
| Dramatiq → Ollama     | HTTP REST      | LLM inference (Qwen3-4B)  |
| Dramatiq → External   | HTTPS          | CTI data fetching           |
| Backend → Redis       | Redis protocol | Cache reads/writes          |

---

## 10. Development Roadmap

### Phase 1 — Foundation (Weeks 1–2)

- Docker Compose environment (PostgreSQL, Redis, Qdrant, Ollama)
- Database schema and Alembic migrations
- JWT authentication + RBAC (Admin/Analyst/Viewer)
- Basic Next.js shell with login/register pages
- Health check endpoints

### Phase 2 — Architecture Module (Weeks 3–4)

- PDF/DOCX/TXT upload and text extraction
- Qwen3-4B profile extraction (zones, assets, services → structured JSON)
- Semantic chunking + BGE-M3 embedding → Qdrant
- RAG chatbot with LangGraph, SSE streaming, source attribution

### Phase 3 — CTI Pipeline (Weeks 5–7)

- RSS feed fetcher + CISA KEV + EPSS ingestion workers
- Content cleaning and normalization
- Regex-first IOC extraction + SecureBERT 2.0 NER enhancement
- mDeBERTa zero-shot classification + MITRE ATT&CK mapping
- NVD CVE enrichment + article embedding → Qdrant

### Phase 4 — Scoring & AI Summaries (Weeks 8–9)

- Deterministic relevance + risk scoring engine (pure Python)
- Architecture ↔ threat matching (rule-based + semantic)
- Qwen3-4B threat summaries and remediation generation
- Threat Radar UI, IOC Explorer, threat detail pages

### Phase 5 — Tickets & Polish (Weeks 10–12)

- Trello ticket automation (auto-create HIGH/CRITICAL)
- Fernet-encrypted API key management
- Settings page (feeds, architecture, integrations)
- Dashboard stats, UI polish, demo data seeding
- Testing (unit + integration), documentation

---

## 11. Team & Hardware Constraints

### Team

- **7 students** — university capstone project
- Mixed skillset: frontend, backend, ML/AI, DevOps, cybersecurity
- Semester timeline (~12 weeks active development)

### Hardware Targets

| Component | Minimum              | Recommended                 |
| --------- | -------------------- | --------------------------- |
| RAM       | 12 GB                | 16–32 GB                    |
| GPU       | GTX 1660 (6 GB VRAM) | RTX 3060+ (8+ GB VRAM)      |
| CPU       | Intel i7 12th gen    | Intel i7 12th gen+          |
| Storage   | 50 GB free           | 100 GB free (models + data) |
| OS        | Windows 11 + WSL2    | Ubuntu 22.04 LTS            |

### Model Memory Footprint

With Qwen3-4B-Instruct at 4-bit quantization (~2–2.5 GB VRAM), the total AI stack fits comfortably on a 6 GB GPU card. On 8 GB+ cards, all models can be resident simultaneously:

| Model                | VRAM      | Load Strategy                       |
| -------------------- | --------- | ----------------------------------- |
| Qwen3-4B (Ollama)  | ~2–2.5 GB | Always loaded via Ollama            |
| BGE-M3 (embeddings)  | ~1.2 GB   | Singleton, loaded at worker startup |
| BGE Reranker         | ~1.2 GB   | Loaded on chatbot demand            |
| SecureBERT 2.0 (NER)     | ~0.5 GB   | Loaded by CTI ingestion workers     |
| mDeBERTa (zero-shot) | ~1 GB     | Loaded by CTI ingestion workers     |

---

## 12. Design Principles

### Principle 1: LLM Only for Natural Language Generation

The LLM (Qwen3-4B-Instruct) is **strictly restricted** to generation tasks:

- Chatbot RAG answers
- Architecture profile extraction (structured JSON from unstructured text)
- Threat summaries
- Remediation guidance
- Ticket draft descriptions

The LLM is **never used** for:

- IOC extraction (regex-first, NER enhancement)
- Threat scoring (deterministic Python, additive points model)
- Classification (dedicated zero-shot model: mDeBERTa)
- Entity extraction (dedicated NER model: SecureBERT 2.0)

### Principle 2: Regex-First IOC Extraction

IOC extraction always starts with deterministic regex patterns (IPv4, domains, CVEs, hashes, etc.). SecureBERT 2.0 NER enhances but never replaces regex. This ensures reliability and auditability.

### Principle 3: Deterministic Scoring

Threat scoring uses an **additive points model** — pure Python functions that compute relevance (0–100) and risk (0–100) scores. No LLM involvement. Scores are explainable via template-based text (no hallucination risk).

### Principle 4: Modular Architecture

Each feature (auth, architecture, chatbot, CTI, scoring, remediation, tickets) is an independent module with its own router, service, models, and schemas. Modules communicate via service-layer function calls — never HTTP between modules.

### Principle 5: All AI Runs Locally

No architecture data, threat intelligence, or user queries are sent to external AI APIs. All inference happens on local hardware via Ollama (LLM) and HuggingFace (embeddings, NER, classification).

### Principle 6: Graceful Degradation

Every AI component has a fallback:

- LLM unavailable → template-based output or raw text excerpt
- Reranker fails → use top-5 from vector search directly
- NER fails → regex-only IOC extraction continues
- Classifier fails → default to "Other" category

---

## 13. Documentation Map

This documentation is organized into three tiers:

| Document                                                         | Purpose                                                      |
| ---------------------------------------------------------------- | ------------------------------------------------------------ |
| **00_PROJECT_OVERVIEW.md** (this file)                           | Project scope, vision, stack, roadmap                        |
| [01_TECHNICAL_SPECIFICATION.md](./01_TECHNICAL_SPECIFICATION.md) | Unified technical spec: all features, APIs, DB, ML pipelines |
| **Feature Files** (in `features/`)                               | Deep-dive per feature                                        |

### Feature Documentation

| #   | Feature                         | File                                                                       |
| --- | ------------------------------- | -------------------------------------------------------------------------- |
| 1   | Authentication & RBAC           | [features/01_AUTHENTICATION.md](./features/01_AUTHENTICATION.md)           |
| 2   | Architecture Upload & Profiling | [features/02_ARCHITECTURE_UPLOAD.md](./features/02_ARCHITECTURE_UPLOAD.md) |
| 3   | RAG Chatbot                     | [features/03_CHATBOT_RAG.md](./features/03_CHATBOT_RAG.md)                 |
| 4   | CTI Ingestion Pipeline          | [features/04_CTI_PIPELINE.md](./features/04_CTI_PIPELINE.md)               |
| 5   | IOC Extraction                  | [features/05_IOC_EXTRACTION.md](./features/05_IOC_EXTRACTION.md)           |
| 6   | Scoring Engine                  | [features/06_SCORING_ENGINE.md](./features/06_SCORING_ENGINE.md)           |
| 7   | Remediation Generation          | [features/07_REMEDIATION.md](./features/07_REMEDIATION.md)                 |
| 8   | Ticket Automation (Trello)      | [features/08_TICKET_AUTOMATION.md](./features/08_TICKET_AUTOMATION.md)     |
| 9   | Dashboard UI                    | [features/09_DASHBOARD_UI.md](./features/09_DASHBOARD_UI.md)               |
| 10  | Database Design                 | [features/10_DATABASE_DESIGN.md](./features/10_DATABASE_DESIGN.md)         |


