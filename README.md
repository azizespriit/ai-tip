# AI-TIP — AI Threat Intelligence Platform

An architecture-aware Cyber Threat Intelligence platform that correlates external threats against your IT infrastructure. Built for SOC analysts who need contextual threat prioritization, not raw feed noise.

AI-TIP ingests CTI feeds (RSS, CISA KEV, EPSS, NVD), extracts IOCs and entities via ML models, maps MITRE ATT&CK techniques, enriches CVEs, embeds everything into a vector store, and lets analysts query their threat landscape through a RAG-powered chatbot — all scoped to the user's uploaded architecture.

---

## Key Features

| Feature | Status | Description |
|---------|--------|-------------|
| **Authentication & RBAC** | ✅ Operational | JWT auth with refresh token rotation, bcrypt, rate limiting, account lockout, 3 roles (Admin, Analyst, Viewer) |
| **Architecture Upload** | ✅ Operational | PDF/DOCX/TXT ingestion, LLM-based profile extraction (zones, assets, services), semantic chunking, per-user vector indexing |
| **RAG Chatbot** | ✅ Operational | Multi-turn architecture-aware assistant with hybrid retrieval, reranking, SSE streaming, source attribution |
| **CTI Pipeline** | ✅ Operational | 5-stage ingestion pipeline (Fetch → Clean → Extract → Enrich → Embed) with circuit breakers, dedup, and job tracking |
| **IOC Extraction** | ✅ Operational | 10 IOC types via regex + SecureBERT NER, defanging, whitelist filtering, confidence scoring |
| **Scoring Engine** | ⬜ Designed | Architecture-aware threat scoring (spec exists, implementation pending) |
| **Remediation** | ⚠️ Partial | Endpoint exists, currently generates template-based guidance |
| **Ticket Automation** | ⬜ Designed | Trello integration (spec exists, backend endpoints pending) |
| **Dashboard** | ✅ Operational | Role-based dashboards, pipeline monitoring, severity distribution, dark/light theme |

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     Frontend (Next.js 16)                       │
│        App Router · React 19 · Tailwind 4 · shadcn/ui          │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST + SSE
┌────────────────────────────▼────────────────────────────────────┐
│                     Backend (FastAPI)                            │
│  8 Vertical Slices: auth, architecture, chatbot, cti,          │
│                     ioc, scoring, remediation, tickets          │
├─────────────────┬──────────────┬────────────────────────────────┤
│   Dramatiq      │  APScheduler │  Uvicorn (API Server)         │
│   Workers       │  (Cron Jobs) │  /api/v1/*                    │
└────────┬────────┴──────┬───────┴─────────┬──────────────────────┘
         │               │                 │
    ┌────▼────┐   ┌──────▼──────┐   ┌──────▼──────┐   ┌─────────┐
    │  Redis  │   │ PostgreSQL  │   │   Qdrant    │   │ Ollama  │
    │  7.x    │   │    16       │   │  (Vector)   │   │ (LLM)   │
    │ MQ+Cache│   │   26 tables │   │ 2 collections│  │ Qwen3-4B│
    └─────────┘   └─────────────┘   └─────────────┘   └─────────┘
```

**Backend pattern**: Vertical Slice Architecture with lightweight DDD. Each slice owns its router, schemas, models, repository, and services.

**Worker pattern**: No Celery. Dramatiq actors handle async processing across 5 queues (ingestion, processing, enrichment, embedding, heartbeat). APScheduler triggers ingestion schedules.

**AI/ML stack**:
- **Qwen3-4B** via Ollama — architecture profile extraction, chatbot generation, remediation drafting
- **BAAI/bge-m3** — dense embedding (1024-dim) for semantic search
- **BAAI/bge-reranker-v2-m3** — cross-encoder reranking
- **SecureBERT 2.0** — cybersecurity NER (threat actors, malware, tools, vulnerabilities)
- **mDeBERTa-v3** — zero-shot article classification (attack type, sector, article type)
- **SecBERT** — MITRE ATT&CK technique mapping

---

## Tech Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| Frontend | Next.js (App Router) | 16.1.6 |
| Frontend | React | 19.2.3 |
| Frontend | TypeScript | 5.x |
| Frontend | Tailwind CSS | 4.x |
| Frontend | shadcn/ui + Radix UI | 4.x / 1.4.3 |
| Frontend | Zustand | 5.0.11 |
| Frontend | TanStack React Query | 5.90.21 |
| Backend | FastAPI | 0.115.0 |
| Backend | Python | 3.13 |
| Backend | SQLAlchemy | 2.0.31 |
| Backend | Alembic | 1.13.2 |
| Backend | Pydantic | 2.8.2 |
| Backend | Dramatiq (Redis broker) | 1.17.1 |
| Backend | APScheduler | 3.10.4 |
| Database | PostgreSQL | 16.x |
| Vector DB | Qdrant | Latest |
| Cache / MQ | Redis | 7.x |
| LLM Runtime | Ollama | 0.3.1+ |
| ML | PyTorch | 2.11.0 |
| ML | Transformers (HuggingFace) | 4.57.1 |
| ML | Sentence-Transformers | 5.3.0 |

---

## Repository Structure

```
├── backend/                    # FastAPI backend application
│   ├── app/
│   │   ├── main.py             # FastAPI app factory, middleware, router registration
│   │   ├── scheduler.py        # APScheduler entry point (CTI cron jobs)
│   │   ├── tasks.py            # Dramatiq actor registration, ML model warmup
│   │   ├── healthcheck.py      # Health check endpoints (worker, scheduler, services)
│   │   ├── core/               # Cross-cutting: config, DB, security, middleware, logging
│   │   ├── slices/             # 8 vertical slices (auth, architecture, chatbot, cti, ...)
│   │   └── cli/                # CLI tools (model warmup/download)
│   ├── alembic/                # Database migrations
│   ├── script/                 # Admin seed script
│   ├── uploads/                # File upload storage
│   ├── Dockerfile              # Worker container image
│   ├── requirements.txt        # Production dependencies
│   ├── requirements-dev.txt    # Dev dependencies (pytest, black, ruff, mypy)
│   ├── pytest.ini              # Test configuration
│   └── .env.example            # Environment variable reference
│
├── frontend/                   # Next.js frontend application
│   ├── app/                    # App Router pages
│   │   ├── (auth)/             # Login, register (guest-only)
│   │   └── dashboard/          # Authenticated dashboard routes
│   ├── features/               # Feature modules (auth, chat, threats, iocs, ...)
│   ├── components/             # Global components (providers, theme toggle)
│   ├── shared/ui/              # Reusable UI components (data table, ...)
│   ├── lib/                    # API client, utilities
│   └── package.json
│
├── docker/
│   └── docker-compose.yml      # Infrastructure stack (Postgres, Redis, Qdrant, pgAdmin)
│
├── docs/                       # Project documentation
│   ├── 00_PROJECT_OVERVIEW.md
│   ├── 01_TECHNICAL_SPECIFICATION.md
│   └── features/               # Per-feature specification documents
│
└── scripts/                    # Project-level scripts (placeholder)
```

---

## Prerequisites

- **Python** 3.13+
- **Node.js** 20+ and npm
- **Docker** and Docker Compose
- **Ollama** installed locally with the `qwen3:4b-instruct` model pulled
- **GPU** (recommended): 6+ GB VRAM for ML model inference. CPU-only works but is significantly slower.
- **Disk space**: ~5 GB for HuggingFace model cache

### Pull the Ollama model

```bash
ollama pull qwen3:4b-instruct
```

---

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd projet
```

### 2. Start infrastructure services

```bash
cd docker
docker compose up -d
```

This starts PostgreSQL 16, Redis 7, Qdrant, and pgAdmin. Wait for all health checks to pass.

### 3. Set up the backend

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv
# Windows
.venv\Scripts\Activate.ps1
# Linux/macOS
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # for development

# Configure environment
cp .env.example .env
# Edit .env — at minimum set JWT_SECRET_KEY to a secure random value
```

### 4. Initialize the database

```bash
cd backend
alembic upgrade head
```

### 5. (Optional) Seed admin accounts

```bash
cd backend
python -m script.seed_admins
```

### 6. (Optional) Pre-download ML models

```bash
cd backend
python -m app.cli.warmup
```

Downloads all 5 HuggingFace models to the local cache. Without this step, models are downloaded on first use.

### 7. Set up the frontend

```bash
cd frontend
npm install
```

---

## Environment Configuration

All backend configuration is driven by environment variables. See [`backend/.env.example`](backend/.env.example) for the full reference.

### Critical variables to configure

| Variable | Purpose | Default |
|----------|---------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+psycopg://threat_user:pi2026@localhost:5432/pi2026` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `QDRANT_URL` | Qdrant HTTP endpoint | `http://localhost:16633` |
| `OLLAMA_BASE_URL` | Ollama API endpoint | `http://localhost:11434` |
| `OLLAMA_MODEL` | LLM model name | `qwen3:4b-instruct` |
| `JWT_SECRET_KEY` | **Must change** — JWT signing secret | `change-this-local-jwt-secret` |
| `FERNET_KEY` | Encryption key for API tokens at rest | Placeholder |
| `CORS_ALLOW_ORIGINS` | Allowed frontend origins | `http://localhost:3000` |

### Model configuration

| Variable | Purpose | Default |
|----------|---------|---------|
| `LLM_EMBEDDING_MODEL` | Sentence embedding model | `BAAI/bge-m3` |
| `LLM_RERANKER_MODEL` | Cross-encoder reranker | `BAAI/bge-reranker-v2-m3` |
| `HF_HOME` | HuggingFace model cache directory | System default |
| `HF_DEVICE` | Inference device (`auto`, `cuda`, `cpu`) | `auto` |

---

## Running Locally

### Start the backend API server

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Start the Dramatiq workers

```bash
cd backend
dramatiq app.tasks --processes 2 --threads 4
```

### Start the scheduler (CTI cron jobs)

```bash
cd backend
python -m app.scheduler
```

### Start the frontend

```bash
cd frontend
npm run dev
```

The frontend runs at `http://localhost:3000`, the backend API at `http://localhost:8000`.

---

## Running with Docker

### Infrastructure only (recommended for development)

```bash
cd docker
docker compose up -d
```

Starts PostgreSQL, Redis, Qdrant, and pgAdmin. Run backend and frontend locally for hot-reload.

### Full stack including backend workers

```bash
cd docker
docker compose --profile backend up -d
```

Adds `backend-worker` and `backend-scheduler` containers. The API server is not included in the compose file — run it locally or add a service entry.

### Service ports

| Service | Port |
|---------|------|
| Backend API | 8000 |
| Frontend | 3000 |
| PostgreSQL | 5432 |
| Redis | 6379 |
| Qdrant HTTP | 6333 (mapped via `QDRANT_HTTP_PORT`) |
| Qdrant gRPC | 6334 (mapped via `QDRANT_GRPC_PORT`) |
| pgAdmin | Configurable via `PGADMIN_PORT` |
| Ollama | 11434 |

---

## Database Migrations

Migrations are managed by Alembic with SQLAlchemy model autogeneration.

```bash
cd backend

# Apply all pending migrations
alembic upgrade head

# Create a new migration after model changes
alembic revision --autogenerate -m "description_of_change"

# Downgrade one revision
alembic downgrade -1

# Check current revision
alembic current
```

---

## Available Commands

### Backend

| Command | Purpose |
|---------|---------|
| `uvicorn app.main:app --reload` | Start API server with hot-reload |
| `dramatiq app.tasks --processes 2 --threads 4` | Start Dramatiq workers |
| `python -m app.scheduler` | Start APScheduler (CTI cron jobs) |
| `alembic upgrade head` | Run database migrations |
| `alembic revision --autogenerate -m "msg"` | Generate new migration |
| `python -m script.seed_admins` | Seed admin user accounts |
| `python -m app.cli.warmup` | Pre-download ML models |
| `python -m app.cli.warmup --list` | List required ML models |

### Frontend

| Command | Purpose |
|---------|---------|
| `npm run dev` | Start dev server (port 3000) |
| `npm run build` | Production build |
| `npm run start` | Start production server |
| `npm run lint` | Run ESLint |

---

## Testing

### Backend

```bash
cd backend
pytest
```

Test configuration in `pytest.ini`:
- Import mode: `importlib`
- Async fixture scope: `function`
- Tests are co-located within slices: `app/slices/*/tests/`

### Code quality tools

```bash
cd backend

# Formatting
black .

# Linting
ruff check .

# Type checking
mypy .
```

### Frontend

```bash
cd frontend
npm run lint
```

---

## API Endpoints

The backend exposes the following route groups under `/api/v1`:

| Prefix | Slice | Key Endpoints |
|--------|-------|---------------|
| `/api/v1/auth` | Authentication | `POST /login`, `POST /register`, `POST /refresh`, `POST /logout`, `GET /me`, `GET /users` |
| `/api/v1/architecture` | Architecture | `POST /upload`, `GET /status/{id}`, `GET /profile/{id}`, `POST /retry/{id}` |
| `/api/v1/chat` | Chatbot | `POST /sessions`, `POST /sessions/{id}/messages` (SSE), `GET /sessions` |
| `/api/v1/cti` | CTI Pipeline | `GET /articles`, `GET /articles/{id}`, `POST /ingest`, `GET /sources`, `POST /sources`, `GET /stats` |
| `/api/v1/iocs` | IOC Explorer | `GET /` (filtered listing with 10+ query params) |
| `/api/v1/scoring` | Scoring | `GET /scores`, `GET /scores/{article_id}` |
| `/api/v1/remediations` | Remediation | `GET /`, `GET /{id}` |
| `/api/v1/tickets` | Tickets | (endpoints pending) |
| `/health` | Health Check | Multi-service health status |

---

## CTI Pipeline

The Cyber Threat Intelligence pipeline processes external feeds through 5 stages:

```
Stage 1: Fetch       RSS/KEV/EPSS feeds → candidates → dedup → articles (status: raw)
    │
Stage 2: Clean       HTML extraction → normalization → language → quality scoring (status: cleaned)
    │
Stage 3: Extract     IOC regex + SecureBERT NER + mDeBERTa classification + ATT&CK mapping (status: extracted)
    │
Stage 4: Enrich      NVD CVSS + EPSS scores + CISA KEV cross-reference per CVE (status: enriched)
    │
Stage 5: Embed       BGE-M3 embedding → Qdrant upsert with full metadata payload (status: embedded)
```

**Scheduling**: APScheduler triggers ingestion — RSS every 60 min, KEV every 6 hours, EPSS daily at 02:00 UTC.

**Resilience**: Redis-backed source locks, item locks, circuit breakers (3 failures → 5 min cooldown), exponential backoff retries.

**Queues**: Each stage has a dedicated Dramatiq queue for independent scaling.

---

## Security Notes

- **JWT tokens**: Access tokens (15 min) and refresh tokens (7 days) with rotation and theft detection. Set `JWT_SECRET_KEY` to a cryptographically random value in production.
- **CSRF**: Double-submit cookie pattern protects state-changing endpoints.
- **Password hashing**: bcrypt with configurable cost factor (default 12).
- **Rate limiting**: Redis-backed per-IP login attempt throttling (5 attempts / 15 min).
- **Account lockout**: 5 failed attempts → 900 second cooldown.
- **File uploads**: Magic-byte MIME validation, configurable size limit (default 20 MB).
- **CORS**: Explicitly configured allowed origins. Do not use `*` in production.
- **Secrets**: Never commit `.env` files. The `.gitignore` excludes all `.env*` except `.env.example`.

---

## Known Limitations

- **Scoring Engine**: Module exists but implementation is pending. Threat scores are not computed.
- **Ticket Automation**: Backend endpoints are not yet implemented. Frontend UI exists but is non-functional.
- **Remediation**: Currently generates template-based guidance rather than LLM-generated content.
- **No CI/CD**: No GitHub Actions, Jenkins, or other automation pipeline is configured.
- **IOC precision**: Filename regex can match `.exe`/`.py` extensions as domain indicators (false positives).
- **Single-region**: No multi-region deployment configuration. Designed for single-instance or local deployment.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on code standards, branch naming, PR requirements, and the development workflow.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
