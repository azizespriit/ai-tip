# Feature: CTI Ingestion Pipeline

> **Module:** `cti`  
> **API Prefix:** `/api/v1/cti`  
> **LLM Required:** No (uses SecureBERT 2.0 NER + mDeBERTa classifier, not the LLM)  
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

5-stage Dramatiq-driven pipeline that ingests Cyber Threat Intelligence from external sources (RSS feeds, CISA KEV, FIRST EPSS, NVD), normalizes content, extracts IOCs and entities, enriches with CVE data, and embeds articles into Qdrant for semantic search. All stages are idempotent and fault-tolerant with circuit breakers.

---

## 2. Functional Requirements

| ID        | Requirement                                              | Priority |
| --------- | -------------------------------------------------------- | -------- |
| FR-CTI-01 | Ingest from RSS feeds on configurable schedule           | P0       |
| FR-CTI-02 | Ingest CISA KEV catalog (every 6h)                       | P0       |
| FR-CTI-03 | Fetch EPSS scores for discovered CVEs (daily)            | P0       |
| FR-CTI-04 | Clean and normalize HTML/raw content                     | P0       |
| FR-CTI-05 | Deduplicate articles (URL + content hash + fuzzy title)  | P0       |
| FR-CTI-06 | Extract IOCs via regex (primary) + NER (enhancement)     | P0       |
| FR-CTI-07 | Classify articles via zero-shot (mDeBERTa, 9 categories) | P0       |
| FR-CTI-08 | Map articles to MITRE ATT&CK techniques (keyword-based)  | P0       |
| FR-CTI-09 | Enrich CVEs with NVD data (CVSS, CPE)                    | P0       |
| FR-CTI-10 | Embed articles (BGE-M3) into Qdrant                      | P0       |
| FR-CTI-11 | Track pipeline job status per ingestion run              | P1       |
| FR-CTI-12 | Circuit breakers for external APIs                       | P1       |
| FR-CTI-13 | Admin can add/remove/configure CTI sources               | P1       |

---

## 3. Technical Design

### 3.1 5-Stage Pipeline

```
Stage 1: RAW FETCH
  ├── RSS feeds (every 1h per source)
  │   └── Parse XML → extract title, url, summary, published_at
  ├── CISA KEV (every 6h)
  │   └── JSON API → extract CVE entries with metadata
  └── EPSS (daily 02:00 UTC)
      └── JSON API → bulk CVE probability scores

          │
          ▼

Stage 2: CLEAN & NORMALIZE
  ├── Strip HTML tags, boilerplate, navigation, cookie banners
  ├── Normalize whitespace, encoding
  ├── Language detection (English only for MVP)
  └── Compute content SHA-256 hash

          │
          ▼

Stage 3: EXTRACT & CLASSIFY
  ├── Regex IOC extraction (10 types) → iocs table
  ├── SecureBERT 2.0 NER → threat_entities table
  │   (malware, APT groups, tools, products, vendors)
  ├── mDeBERTa zero-shot → cti_article_tags table
  │   (9 categories, confidence ≥ 0.5)
  └── MITRE ATT&CK keyword mapping → cti_article_attack_techniques

          │
          ▼

Stage 4: ENRICH
  ├── CVEs found → query NVD API (CVSS v3.1, CPE matches)
  ├── CVEs found → query EPSS API (exploitation probability)
  ├── CVEs found → check CISA KEV (active exploitation flag)
  └── Store enrichments in cves + article_cves tables

          │
          ▼

Stage 5: EMBED & STORE
  ├── BGE-M3 encode cleaned article text → 1024-dim vector
  ├── Upsert into Qdrant cti_articles collection
  │   Payload: article_id, title, source, published_at, category
  └── Update article status to "embedded"
```

### 3.2 API Endpoints

| Method | Path                        | Auth    | Description                                                       |
| ------ | --------------------------- | ------- | ----------------------------------------------------------------- |
| GET    | `/api/v1/cti/articles`      | Viewer+ | List articles (paginated, filterable by severity, category, date) |
| GET    | `/api/v1/cti/articles/{id}` | Viewer+ | Get article detail with IOCs, CVEs, tags, entities                |
| POST   | `/api/v1/cti/ingest`        | Admin   | Trigger manual ingestion run                                      |
| GET    | `/api/v1/cti/sources`       | Admin   | List configured CTI sources                                       |
| POST   | `/api/v1/cti/sources`       | Admin   | Add new CTI source                                                |
| PATCH  | `/api/v1/cti/sources/{id}`  | Admin   | Update source config                                              |
| DELETE | `/api/v1/cti/sources/{id}`  | Admin   | Remove CTI source                                                 |

### 3.3 Database Schema

**Table: `cti_sources`**

| Column          | Type          | Constraints                                  |
| --------------- | ------------- | -------------------------------------------- |
| id              | UUID          | PK                                           |
| name            | VARCHAR(255)  | NOT NULL, UNIQUE                             |
| source_type     | VARCHAR(20)   | CHECK IN (rss, api, manual)                  |
| url             | VARCHAR(1024) | NOT NULL                                     |
| trust_level     | VARCHAR(10)   | CHECK IN (high, medium, low), DEFAULT medium |
| fetch_interval  | INTEGER       | Seconds, DEFAULT 3600                        |
| is_active       | BOOLEAN       | DEFAULT TRUE                                 |
| last_fetched_at | TIMESTAMPTZ   |                                              |
| created_at      | TIMESTAMPTZ   | DEFAULT NOW()                                |

**Table: `cti_articles`**

| Column          | Type          | Constraints                                         |
| --------------- | ------------- | --------------------------------------------------- |
| id              | UUID          | PK                                                  |
| source_id       | UUID          | FK → cti_sources, CASCADE                           |
| title           | VARCHAR(1024) | NOT NULL                                            |
| url             | VARCHAR(2048) | NOT NULL, UNIQUE                                    |
| content_hash    | VARCHAR(64)   | NOT NULL, UNIQUE (SHA-256)                          |
| raw_content     | TEXT          |                                                     |
| cleaned_content | TEXT          |                                                     |
| published_at    | TIMESTAMPTZ   |                                                     |
| fetched_at      | TIMESTAMPTZ   | DEFAULT NOW()                                       |
| status          | VARCHAR(20)   | CHECK IN (raw, cleaned, enriched, embedded, failed) |
| language        | VARCHAR(10)   |                                                     |
| word_count      | INTEGER       |                                                     |
| qdrant_point_id | VARCHAR(64)   |                                                     |
| created_at      | TIMESTAMPTZ   | DEFAULT NOW()                                       |
| updated_at      | TIMESTAMPTZ   | DEFAULT NOW()                                       |

**Table: `cti_article_tags`**

| Column        | Type         | Constraints                |
| ------------- | ------------ | -------------------------- |
| id            | UUID         | PK                         |
| article_id    | UUID         | FK → cti_articles, CASCADE |
| tag           | VARCHAR(100) | NOT NULL                   |
| confidence    | FLOAT        | NOT NULL                   |
| model_version | VARCHAR(100) |                            |
| UNIQUE        |              | (article_id, tag)          |

**Table: `cti_article_attack_techniques`**

| Column         | Type         | Constraints                |
| -------------- | ------------ | -------------------------- |
| id             | UUID         | PK                         |
| article_id     | UUID         | FK → cti_articles, CASCADE |
| technique_id   | VARCHAR(20)  | NOT NULL (e.g., T1566)     |
| technique_name | VARCHAR(255) | NOT NULL                   |
| confidence     | FLOAT        |                            |
| UNIQUE         |              | (article_id, technique_id) |

**Table: `ingestion_jobs`**

| Column             | Type        | Constraints                                    |
| ------------------ | ----------- | ---------------------------------------------- |
| id                 | UUID        | PK                                             |
| source_id          | UUID        | FK → cti_sources                               |
| status             | VARCHAR(20) | CHECK IN (pending, running, completed, failed) |
| articles_fetched   | INTEGER     | DEFAULT 0                                      |
| articles_processed | INTEGER     | DEFAULT 0                                      |
| articles_failed    | INTEGER     | DEFAULT 0                                      |
| error_message      | TEXT        |                                                |
| started_at         | TIMESTAMPTZ |                                                |
| completed_at       | TIMESTAMPTZ |                                                |
| created_at         | TIMESTAMPTZ | DEFAULT NOW()                                  |

### 3.4 ML Models Used (Non-LLM)

| Model                              | Task                     | Confidence Threshold |
| ---------------------------------- | ------------------------ | -------------------- |
| ehsanaghaei/SecureBERT 2.0             | Cyber entity NER         | ≥ 0.7                |
| MoritzLaurer/mDeBERTa-v3-base-xnli | Zero-shot classification | ≥ 0.5                |
| BAAI/bge-m3                        | Article embedding        | —                    |
| Regex Engine                       | IOC extraction (primary) | 1.0                  |

---

## 4. Implementation Details

### 4.1 Default Feed Sources

| Source            | Type | URL Pattern                          | Interval    | Trust  |
| ----------------- | ---- | ------------------------------------ | ----------- | ------ |
| CISA KEV          | API  | CISA catalog endpoint                | 6h          | High   |
| FIRST EPSS        | API  | `https://api.first.org/data/v1/epss` | Daily 02:00 | High   |
| US-CERT           | RSS  | US-CERT RSS feed                     | 1h          | High   |
| Krebs on Security | RSS  | Krebs RSS feed                       | 1h          | High   |
| BleepingComputer  | RSS  | BleepingComputer RSS                 | 1h          | Medium |
| The Hacker News   | RSS  | TheHackerNews RSS                    | 1h          | Medium |

### 4.2 Deduplication Strategy (3 Layers)

1. **URL uniqueness:** UNIQUE constraint on `cti_articles.url` — rejects exact duplicate URLs
2. **Content hash:** SHA-256 of cleaned_content — catches same article from different URLs
3. **Fuzzy title matching (post-MVP):** Levenshtein/Jaccard similarity on titles — catches rewritten versions

### 4.3 Zero-Shot Classification Categories

| Category      | Description                                 |
| ------------- | ------------------------------------------- |
| Ransomware    | Ransomware attacks, encryption, extortion   |
| APT           | Advanced persistent threat, state-sponsored |
| Phishing      | Phishing campaigns, social engineering      |
| Vulnerability | New CVEs, exploits, patches                 |
| DDoS          | Denial of service attacks                   |
| Data Breach   | Data leaks, unauthorized access             |
| Supply Chain  | Third-party software compromise             |
| Malware       | General malware (RATs, trojans, worms)      |
| Other         | Uncategorized                               |

### 4.4 MITRE ATT&CK Keyword Mapping

Keyword-based mapping (not ML) — scan article text for technique indicators:

| Keyword Pattern                 | Technique                                 |
| ------------------------------- | ----------------------------------------- |
| phishing, spearphishing         | T1566 (Phishing)                          |
| credential dump, password spray | T1003 (Credential Dumping)                |
| lateral movement, psexec        | T1021 (Remote Services)                   |
| powershell, cmd.exe             | T1059 (Command and Scripting Interpreter) |
| registry, scheduled task        | T1053 (Scheduled Task/Job)                |
| exfiltration, data theft        | T1041 (Exfiltration Over C2)              |
| ransomware, encryption          | T1486 (Data Encrypted for Impact)         |

### 4.5 Circuit Breakers

External API calls use circuit breaker pattern:

```
State: CLOSED (normal)
  → 3 consecutive failures → State: OPEN (block calls for 5 min)
  → After 5 min → State: HALF-OPEN (allow 1 trial call)
  → Trial succeeds → State: CLOSED
  → Trial fails → State: OPEN (another 5 min)

Redis key: circuit_breaker:{service_name}
TTL: 300 seconds (5 min)
```

### 4.6 Dramatiq Actor Scheduling

| Task                         | Schedule         | Queue      |
| ---------------------------- | ---------------- | ---------- |
| RSS feed fetch (all sources) | Every 1h         | ingestion  |
| CISA KEV sync                | Every 6h         | ingestion  |
| EPSS score update            | Daily 02:00 UTC  | enrichment |
| Article processing pipeline  | On new article   | processing |
| NVD CVE enrichment           | On CVE discovery | enrichment |
| Article embedding            | After enrichment | embedding  |

### 4.7 Error Handling

| Scenario                 | Handling                                                 |
| ------------------------ | -------------------------------------------------------- |
| RSS feed unreachable     | Log warning, skip source, retry next cycle               |
| NVD API rate limit (429) | Exponential backoff (1s, 2s, 4s), max 3 retries          |
| EPSS API down            | Use cached scores, log degradation                       |
| SecureBERT 2.0 fails         | Continue with regex-only IOCs                            |
| mDeBERTa fails           | Default to "Other" category                              |
| Embedding fails          | Mark article as "enriched" (not "embedded"), retry later |
| Duplicate article        | Skip silently (UNIQUE constraint)                        |

---

## 5. Dependencies

| Dependency               | Purpose                                       |
| ------------------------ | --------------------------------------------- |
| PostgreSQL               | Articles, IOCs, CVEs, tags, entities, jobs    |
| Qdrant                   | Article embedding storage for semantic search |
| Redis                    | Dramatiq broker, circuit breaker state        |
| Dramatiq + APScheduler   | Scheduled and async task execution            |
| feedparser               | RSS/Atom feed parsing                         |
| BeautifulSoup4           | HTML cleaning and text extraction             |
| SecureBERT 2.0 (HuggingFace) | Cyber entity NER                              |
| mDeBERTa (HuggingFace)   | Zero-shot classification                      |
| BGE-M3 (HuggingFace)     | Article embedding                             |
| httpx / aiohttp          | Async HTTP for external APIs                  |

---

## 6. Testing Strategy

| Test                     | Type        | Description                                         |
| ------------------------ | ----------- | --------------------------------------------------- |
| RSS parsing              | Unit        | Correctly extracts title, url, content from RSS XML |
| HTML cleaning            | Unit        | Strips boilerplate, preserves content               |
| Content dedup (URL)      | Unit        | Same URL rejected by UNIQUE                         |
| Content dedup (hash)     | Unit        | Same content, different URL rejected                |
| Regex IOC extraction     | Unit        | All 10 IOC types detected correctly                 |
| SecureBERT 2.0 NER           | Unit        | Known malware/APT names extracted                   |
| Zero-shot classification | Unit        | Test articles categorized correctly                 |
| ATT&CK mapping           | Unit        | Keywords trigger correct techniques                 |
| NVD enrichment           | Integration | CVE → CVSS data retrieved (mocked API)              |
| Circuit breaker          | Unit        | Opens after 3 failures, closes after recovery       |
| Full pipeline            | Integration | Article goes from raw → embedded                    |
| Ingestion job tracking   | Integration | Job status updates correctly                        |

---

## 7. Acceptance Criteria

- [ ] RSS feeds ingested on 1h schedule per source
- [ ] CISA KEV catalog synced every 6 hours
- [ ] EPSS scores updated daily
- [ ] Articles deduplicated by URL and content hash
- [ ] IOCs extracted (regex-first, NER enhancement)
- [ ] Articles classified into 9 categories (zero-shot)
- [ ] MITRE ATT&CK techniques mapped via keywords
- [ ] CVEs enriched with CVSS, EPSS, KEV status
- [ ] Articles embedded in Qdrant for semantic search
- [ ] Circuit breakers prevent cascade failures on API outages
- [ ] Pipeline status tracked per ingestion job
- [ ] Admin can manage feed sources via API


