# Feature: CTI Ingestion Pipeline (Revised)

> **Module:** `cti`  
> **API Prefix:** `/api/v1/cti`  
> **LLM Required:** No (uses specialized non-LLM models for extraction/classification)  
> **Priority:** P0

---

## Table of Contents

1. [Overview](#1-overview)
2. [Functional Requirements](#2-functional-requirements)
3. [Technical Design](#3-technical-design)
4. [Implementation Details](#4-implementation-details)
5. [Dependencies](#5-dependencies)
6. [Testing Strategy](#6-testing-strategy)
7. [Acceptance Criteria](#7-acceptance-criteria)

---

## 1. Overview

This module implements a 5-stage Dramatiq-driven CTI ingestion pipeline that acquires threat-intelligence content from external sources, reconstructs a reliable editorial body, extracts structured CTI signals, enriches CVEs, and embeds articles into Qdrant for semantic search.

The revised design hardens the first two stages:

- **Stage 1 Fetch** becomes a true acquisition pipeline, not a simple feed parser
- **Stage 2 Clean** becomes a true editorial-body reconstruction and content-quality gate

All stages must be:

- idempotent
- traceable
- retry-safe
- failure-isolated
- suitable for replay/reprocessing

---

## 2. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-CTI-01 | Ingest from RSS feeds on configurable schedule | P0 |
| FR-CTI-02 | Ingest CISA KEV catalog on schedule | P0 |
| FR-CTI-03 | Fetch EPSS scores for discovered CVEs on schedule | P0 |
| FR-CTI-04 | Canonicalize URLs before persistence and deduplication | P0 |
| FR-CTI-05 | Fetch full article pages when RSS content is incomplete | P0 |
| FR-CTI-06 | Persist raw fetch artifacts for audit and replay | P0 |
| FR-CTI-07 | Clean and normalize raw content into editorial-quality text | P0 |
| FR-CTI-08 | Compute canonical content hash on cleaned content | P0 |
| FR-CTI-09 | Detect language and reject/flag unsupported content | P0 |
| FR-CTI-10 | Compute content quality / truncation signals before extraction | P0 |
| FR-CTI-11 | Deduplicate articles by canonical URL and cleaned-content hash | P0 |
| FR-CTI-12 | Extract IOCs via regex-first pipeline with validation | P0 |
| FR-CTI-13 | Extract cyber entities via SecureBERT 2.0 | P0 |
| FR-CTI-14 | Classify articles via mDeBERTa | P0 |
| FR-CTI-15 | Map ATT&CK techniques via candidate/evidence-based rules | P0 |
| FR-CTI-16 | Enrich CVEs via NVD, EPSS, and KEV | P0 |
| FR-CTI-17 | Embed cleaned articles into Qdrant | P0 |
| FR-CTI-18 | Track ingestion job status and per-source failures | P1 |
| FR-CTI-19 | Circuit breakers for external APIs and unhealthy sources | P1 |
| FR-CTI-20 | Admin can manage CTI sources via API | P1 |

---

## 3. Technical Design

### 3.1 Revised 5-Stage Pipeline

```text
Stage 1: FETCH
  ├── Select eligible sources by schedule / health / circuit state
  ├── Fetch RSS / API payload / article page
  ├── Normalize raw URL -> canonical URL
  ├── Validate fetched response (non-empty, expected content kind, no block pages)
  ├── Build standardized raw artifact
  ├── Idempotency / pre-dedup check
  ├── Persist raw article + job counters
  └── Dispatch valid new items to Stage 2

          │
          ▼

Stage 2: CLEAN & NORMALIZE
  ├── Detect content kind (HTML article / RSS summary / API body / poor content)
  ├── Extract true editorial body
  │   ├── Primary: Trafilatura
  │   ├── Fallback: Readability-lxml
  │   └── Final fallback: DOM extraction
  ├── Remove boilerplate while preserving useful structure
  ├── Normalize unicode / whitespace / paragraphs
  ├── Detect language
  ├── Compute content quality and truncation signals
  ├── Compute canonical SHA-256 content hash
  ├── Decide usable / degraded / rejected
  └── Persist cleaned article and dispatch to Stage 3

          │
          ▼

Stage 3: EXTRACT & CLASSIFY
  ├── IOC candidate extraction (regex-first)
  ├── IOC normalization + validation + dedup
  ├── SecureBERT 2.0 entity extraction
  ├── mDeBERTa classification
  ├── ATT&CK candidate generation + evidence-based mapping
  └── Persist structured CTI objects

          │
          ▼

Stage 4: ENRICH
  ├── Discover candidate CVEs
  ├── Query NVD
  ├── Query EPSS
  ├── Check KEV
  ├── Merge enrichment results with provenance
  └── Persist cves + article_cves

          │
          ▼

Stage 5: EMBED & STORE
  ├── Prepare article text for embedding
  ├── Encode with BGE-M3
  ├── Upsert into Qdrant cti_articles collection
  └── Mark article as embedded
```

---

### 3.2 Stage 1 — Detailed Workflow

#### Stage 1 Goal
Produce a **reliable raw acquisition artifact** that is:

- traceable
- canonicalized
- deduplicable
- replayable
- safe to send to Stage 2

#### Stage 1 Steps

1. **Select eligible source**
   - active source
   - due by schedule
   - not blocked by circuit breaker
   - not currently locked by another run

2. **Create ingestion job**
   - `status=running`
   - counters initialized
   - source linked

3. **Fetch source payload**
   - RSS / Atom via feed parser
   - JSON API via HTTP client
   - full article page if required

4. **Canonicalize identity**
   - keep `raw_url`
   - compute `canonical_url`
   - remove tracking params
   - normalize fragments and slashes

5. **Validate fetched response**
   - non-empty
   - supported content kind
   - not captcha/login/anti-bot page
   - basic editorial plausibility

6. **Build standardized raw artifact**
   - same internal shape regardless of source type

7. **Pre-dedup / idempotency check**
   - source item already seen?
   - canonical URL already known?
   - article already being processed?

8. **Persist raw article**
   - save raw payload / raw HTML / raw summary
   - set article status to `raw`

9. **Dispatch to Stage 2**
   - only valid and new items proceed

10. **Finalize ingestion job**
   - update fetched / failed counters
   - set status completed or failed

#### Standardized Raw Artifact (conceptual)

```json
{
  "source_id": "uuid",
  "source_type": "rss|api|manual",
  "source_name": "BleepingComputer",
  "raw_url": "https://example.com/article?utm_source=rss",
  "canonical_url": "https://example.com/article",
  "title": "Article title",
  "summary": "Short summary if available",
  "published_at": "2026-03-29T10:00:00Z",
  "raw_content": "<html>...</html>",
  "content_type": "text/html",
  "http_status": 200,
  "fetched_at": "2026-03-29T10:05:00Z",
  "fetch_status": "success"
}
```

#### Stage 1 Best Practices

- always normalize URLs before dedup
- do not trust RSS summaries as full article bodies
- fetch full article pages for editorial content when necessary
- use timeouts, retries, exponential backoff, and jitter
- isolate errors per source
- record fetch failures explicitly
- preserve raw artifact for audit/debug/replay
- add content-kind checks before dispatch to Stage 2
- log by source, not only globally
- support idempotency from the first stage

#### Stage 1 Failure Cases

- feed unreachable
- article page timeout
- anti-bot page
- login-required page
- empty payload
- canonical URL already processed
- malformed RSS / JSON

Handling must be explicit, traceable, and source-isolated.

---

### 3.3 Stage 2 — Detailed Workflow

#### Stage 2 Goal
Convert the raw artifact into a **cleaned editorial-quality text body** that is safe and useful for Stage 3 extraction.

#### Stage 2 Steps

1. **Load raw article**
   - get raw_content, title, summary, URL, content_type

2. **Detect content kind**
   - HTML article
   - RSS summary only
   - structured API payload
   - invalid / poor content

3. **Extract editorial body**
   - primary extractor: Trafilatura
   - fallback: Readability-lxml
   - final fallback: DOM-based extraction

4. **Normalize text conservatively**
   - normalize unicode
   - remove residual boilerplate
   - preserve paragraphs and useful lists
   - preserve IOC-friendly punctuation

5. **Detect language**
   - after cleaning
   - English-only for MVP

6. **Compute quality signals**
   - word count
   - paragraph count
   - probable truncation
   - probable boilerplate contamination
   - CTI keyword density

7. **Compute canonical content hash**
   - SHA-256 on cleaned content

8. **Decide article usability**
   - usable
   - degraded but acceptable
   - rejected

9. **Persist cleaned article**
   - `cleaned_content`
   - `language`
   - `word_count`
   - `content_hash`
   - status `cleaned`

10. **Dispatch to Stage 3**
   - only if content is usable or explicitly allowed as degraded

#### Stage 2 Best Practices

- never rely on plain `BeautifulSoup.get_text()` alone
- separate body extraction from text normalization
- keep raw and cleaned versions
- preserve lists, technical sections, CVE lines, IOC blocks
- detect poor/truncated content before extraction
- compute hash on canonical cleaned content
- record cleaner version and quality flags if possible
- reject invalid pages instead of passing garbage downstream

#### Stage 2 Recommended Extractors

- `trafilatura` as primary extractor
- `readability-lxml` as editorial fallback
- `beautifulsoup4` + `lxml` as controlled fallback / source-specific adjustment
- `unicodedata` for normalization
- `ftfy` optional for broken text repair

#### Stage 2 Outputs

- `cleaned_content`
- `language`
- `word_count`
- `content_hash`
- `is_probably_truncated`
- `content_quality_score` (recommended)
- usability decision

---

### 3.4 API Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/cti/articles` | Viewer+ | List articles (paginated, filterable) |
| GET | `/api/v1/cti/articles/{id}` | Viewer+ | Get article detail with extracted data |
| POST | `/api/v1/cti/ingest` | Admin | Trigger manual ingestion run |
| GET | `/api/v1/cti/sources` | Admin | List sources |
| POST | `/api/v1/cti/sources` | Admin | Add source |
| PATCH | `/api/v1/cti/sources/{id}` | Admin | Update source |
| DELETE | `/api/v1/cti/sources/{id}` | Admin | Remove source |

---

### 3.5 Database Schema (Recommended Adjustments)

#### `cti_sources`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | PK |
| name | VARCHAR(255) | NOT NULL, UNIQUE |
| source_type | VARCHAR(20) | CHECK IN (rss, api, manual) |
| url | VARCHAR(1024) | NOT NULL |
| trust_level | VARCHAR(10) | CHECK IN (high, medium, low), DEFAULT medium |
| fetch_interval | INTEGER | DEFAULT 3600 |
| is_active | BOOLEAN | DEFAULT TRUE |
| last_fetched_at | TIMESTAMPTZ | |
| created_at | TIMESTAMPTZ | DEFAULT NOW() |

#### `cti_articles`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | PK |
| source_id | UUID | FK → cti_sources |
| title | VARCHAR(1024) | NOT NULL |
| url | VARCHAR(2048) | NOT NULL |
| canonical_url | VARCHAR(2048) | RECOMMENDED, indexed |
| content_hash | VARCHAR(64) | NULL until Stage 2 complete |
| raw_content | TEXT | |
| cleaned_content | TEXT | |
| published_at | TIMESTAMPTZ | |
| fetched_at | TIMESTAMPTZ | DEFAULT NOW() |
| status | VARCHAR(20) | CHECK IN (raw, cleaned, extracted, enriched, embedded, failed, rejected) |
| language | VARCHAR(10) | |
| word_count | INTEGER | |
| fetch_error | TEXT | RECOMMENDED |
| clean_error | TEXT | RECOMMENDED |
| content_kind | VARCHAR(30) | RECOMMENDED |
| is_probably_truncated | BOOLEAN | RECOMMENDED |
| qdrant_point_id | VARCHAR(64) | |
| created_at | TIMESTAMPTZ | DEFAULT NOW() |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() |

#### `ingestion_jobs`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | PK |
| source_id | UUID | FK → cti_sources |
| status | VARCHAR(20) | CHECK IN (pending, running, completed, failed) |
| articles_fetched | INTEGER | DEFAULT 0 |
| articles_processed | INTEGER | DEFAULT 0 |
| articles_failed | INTEGER | DEFAULT 0 |
| error_message | TEXT | |
| started_at | TIMESTAMPTZ | |
| completed_at | TIMESTAMPTZ | |
| created_at | TIMESTAMPTZ | DEFAULT NOW() |

Existing downstream tables remain valid.

---

## 4. Implementation Details

### 4.1 Default Feed Sources

| Source | Type | Interval | Trust |
|---|---|---|---|
| CISA KEV | API | 6h | High |
| FIRST EPSS | API | Daily 02:00 UTC | High |
| US-CERT | RSS | 1h | High |
| Krebs on Security | RSS | 1h | High |
| BleepingComputer | RSS | 1h | Medium |
| The Hacker News | RSS | 1h | Medium |

### 4.2 Deduplication Strategy (Revised)

1. **Canonical URL deduplication**
   - deduplicate on normalized/canonical URL, not raw URL only

2. **Cleaned-content hash**
   - SHA-256 on cleaned editorial body

3. **Near-duplicate similarity**
   - optional post-MVP similarity clustering on normalized titles + body

### 4.3 Stage 1 Fetch Technical Notes

- use `httpx` async clients
- configure strict connect/read timeouts
- use retries only for transient failures
- use exponential backoff + jitter
- support per-source circuit breaker state
- log fetch duration and HTTP status
- store raw HTML / raw JSON / raw summary when useful
- maintain source health metrics

### 4.4 Stage 2 Clean Technical Notes

- use `trafilatura` first for body extraction
- fallback to `readability-lxml`
- use `BeautifulSoup4`/`lxml` for source-specific cleanup
- preserve structure: paragraphs, bullets, IOC lines
- compute truncation and poor-content signals
- reject invalid content instead of passing garbage to Stage 3

### 4.5 Downstream Extraction Note

Stage 3 should evolve from:
- keyword-only ATT&CK mapping

toward:
- candidate generation
- evidence span extraction
- confidence-based technique mapping

Stage 3 should also store IOC evidence and normalized values before enrichment.

### 4.6 Scheduling

| Task | Schedule | Queue |
|---|---|---|
| RSS feed fetch | Every 1h | ingestion |
| CISA KEV sync | Every 6h | ingestion |
| EPSS score update | Daily 02:00 UTC | enrichment |
| Article clean/extract pipeline | On new article | processing |
| NVD enrichment | On CVE discovery | enrichment |
| Article embedding | After enrichment | embedding |

### 4.7 Error Handling

| Scenario | Handling |
|---|---|
| RSS feed unreachable | Log warning, mark source failure, retry next cycle |
| Article page timeout | Retry with backoff, then mark fetch failure |
| Anti-bot / login page | Reject content, do not dispatch downstream |
| Poor content / summary only | Mark degraded or reject |
| NVD 429 | Exponential backoff |
| EPSS unavailable | Use cache / log degradation |
| SecureBERT failure | Continue with IOC pipeline if possible |
| Classifier failure | Default category fallback |
| Embedding failure | Keep article enriched, retry embedding later |
| Duplicate article | Skip with duplicate telemetry |

---

## 5. Dependencies

| Dependency | Purpose |
|---|---|
| PostgreSQL | Articles, CTI objects, jobs |
| Qdrant | Article embedding storage |
| Redis | Dramatiq broker, circuit breakers, locks |
| Dramatiq + APScheduler | Scheduled and async jobs |
| feedparser | RSS/Atom parsing |
| httpx | Async HTTP |
| trafilatura | Primary article-body extraction |
| readability-lxml | Editorial fallback extraction |
| beautifulsoup4 | HTML parsing / cleanup |
| lxml | Robust HTML parsing |
| ftfy | Optional text repair |
| SecureBERT 2.0 | Cyber entity NER |
| mDeBERTa | Article classification |
| BGE-M3 | Embedding |

---

## 6. Testing Strategy

### Stage 1 Tests
- RSS feed parsing
- API payload fetch
- canonical URL normalization
- duplicate canonical URL skip
- anti-bot page detection
- fetch timeout handling
- per-source isolation
- ingestion job counters

### Stage 2 Tests
- HTML body extraction with Trafilatura
- fallback to Readability when Trafilatura is weak
- DOM fallback extraction
- boilerplate removal with structure preservation
- truncation detection
- language detection
- content hash stability
- rejection of poor content

### Downstream Tests
- IOC extraction
- entity extraction
- classification
- ATT&CK mapping
- NVD enrichment
- full pipeline integration

---

## 7. Acceptance Criteria

### Stage 1 Fetch
- [ ] Sources are selected only when active, due, and healthy enough to run
- [ ] RSS items are fetched and normalized into canonical URLs
- [ ] Full article pages are fetched when RSS content is incomplete
- [ ] Raw acquisition artifacts are persisted for audit/debug/replay
- [ ] Invalid or blocked pages are detected and not sent downstream
- [ ] Duplicate canonical URLs are skipped safely
- [ ] Fetch failures are isolated by source and visible in job tracking

### Stage 2 Clean
- [ ] Editorial body extraction is performed with primary + fallback strategy
- [ ] Boilerplate is removed without destroying useful structure
- [ ] Cleaned content preserves paragraphs and IOC-relevant lines
- [ ] Language is detected on cleaned text
- [ ] Canonical content hash is computed on cleaned content
- [ ] Poor/truncated/invalid content is flagged or rejected
- [ ] Only usable content proceeds to Stage 3

### Global Pipeline
- [ ] Articles are deduplicated by canonical URL and cleaned-content hash
- [ ] IOCs and entities are extracted from cleaned text
- [ ] CVEs are enriched with NVD / EPSS / KEV
- [ ] Articles are embedded in Qdrant
- [ ] Circuit breakers and retries prevent cascade failures
- [ ] Ingestion jobs are traceable end-to-end
