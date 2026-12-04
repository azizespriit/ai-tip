# Feature: IOC Extraction & Entity Recognition

> **Module:** `ioc`  
> **API Prefix:** `/api/v1/iocs`  
> **LLM Required:** No (regex + SecureBERT 2.0 + mDeBERTa — no Qwen3-4B)  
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

Dual-layer extraction system that identifies Indicators of Compromise (IOCs) and threat entities from CTI articles. The primary layer uses high-precision regex patterns for 10 IOC types (confidence = 1.0). The secondary layer uses SecureBERT 2.0 NER to extract named cyber entities (malware families, APT groups, tools, products, vendors) with confidence ≥ 0.7. Additionally, mDeBERTa-v3-base-xnli performs zero-shot classification into 9 threat categories.

This feature runs as Stage 3 of the CTI pipeline (see [04_CTI_PIPELINE.md](04_CTI_PIPELINE.md)).

---

## 2. Functional Requirements

| ID        | Requirement                                                                              | Priority |
| --------- | ---------------------------------------------------------------------------------------- | -------- |
| FR-IOC-01 | Extract IOCs via regex with defanging support                                            | P0       |
| FR-IOC-02 | Support 10 IOC types: IPv4, IPv6, Domain, URL, MD5, SHA-1, SHA-256, CVE, Email, Filename | P0       |
| FR-IOC-03 | Enhance extraction with SecureBERT 2.0 NER for named entities                                | P0       |
| FR-IOC-04 | Classify articles via mDeBERTa zero-shot (9 categories)                                  | P0       |
| FR-IOC-05 | Deduplicate IOCs per article                                                             | P0       |
| FR-IOC-06 | API: list IOCs with filters (type, article, date range)                                  | P0       |
| FR-IOC-07 | API: article-specific IOC listing                                                        | P0       |
| FR-IOC-08 | Store extraction confidence and model version                                            | P1       |
| FR-IOC-09 | Whitelist common benign domains/IPs (e.g., google.com, 8.8.8.8)                          | P1       |

---

## 3. Technical Design

### 3.1 Extraction Data Flow

```
Cleaned Article Text
        │
        ├──────────────────────────────────┐
        ▼                                  ▼
   Regex IOC Engine                  SecureBERT 2.0 NER
   (10 patterns)                     (Token classifier)
        │                                  │
        ▼                                  ▼
   IOCs with type +                  Entities with type +
   confidence = 1.0                  confidence ≥ 0.7
        │                                  │
        ├──────────────────────────────────┘
        │
        ▼
   Deduplicate by (value, type, article)
        │
        ▼
   Store in `iocs` + `threat_entities` tables
        │
        ▼
   mDeBERTa Zero-Shot Classifier
   (9 categories, confidence ≥ 0.5)
        │
        ▼
   Store in `cti_article_tags` table
```

### 3.2 API Endpoints

| Method | Path                                | Auth     | Description                                            |
| ------ | ----------------------------------- | -------- | ------------------------------------------------------ |
| GET    | `/api/v1/iocs`                      | Viewer+  | List all IOCs (paginated, filters: type, source, date) |
| GET    | `/api/v1/iocs/article/{article_id}` | Viewer+  | IOCs for a specific article                            |
| GET    | `/api/v1/iocs/stats`                | Viewer+  | IOC type distribution and counts                       |
| GET    | `/api/v1/iocs/export`               | Analyst+ | Export IOCs as CSV/JSON                                |

### 3.3 Database Schema

**Table: `iocs`**

| Column         | Type          | Constraints                                                                           |
| -------------- | ------------- | ------------------------------------------------------------------------------------- |
| id             | UUID          | PK                                                                                    |
| article_id     | UUID          | FK → cti_articles, CASCADE                                                            |
| type           | VARCHAR(20)   | NOT NULL, CHECK IN (ipv4, ipv6, domain, url, md5, sha1, sha256, cve, email, filename) |
| value          | VARCHAR(2048) | NOT NULL                                                                              |
| confidence     | FLOAT         | NOT NULL, DEFAULT 1.0                                                                 |
| source_model   | VARCHAR(50)   | 'regex' or 'securebert'                                                               |
| context        | TEXT          | Surrounding sentence                                                                  |
| is_whitelisted | BOOLEAN       | DEFAULT FALSE                                                                         |
| created_at     | TIMESTAMPTZ   | DEFAULT NOW()                                                                         |
| UNIQUE         |               | (article_id, type, value)                                                             |

**Table: `threat_entities`**

| Column        | Type         | Constraints                                          |
| ------------- | ------------ | ---------------------------------------------------- |
| id            | UUID         | PK                                                   |
| article_id    | UUID         | FK → cti_articles, CASCADE                           |
| entity_type   | VARCHAR(30)  | NOT NULL (malware, apt_group, tool, product, vendor) |
| entity_value  | VARCHAR(255) | NOT NULL                                             |
| confidence    | FLOAT        | NOT NULL, ≥ 0.7                                      |
| model_version | VARCHAR(100) |                                                      |
| created_at    | TIMESTAMPTZ  | DEFAULT NOW()                                        |
| UNIQUE        |              | (article_id, entity_type, entity_value)              |

---

## 4. Implementation Details

### 4.1 Regex IOC Patterns

| IOC Type | Pattern                                                                         | Notes                                             |
| -------- | ------------------------------------------------------------------------------- | ------------------------------------------------- |
| IPv4     | `\b(?:\d{1,3}\.){3}\d{1,3}\b`                                                   | Validate octets 0-255; handle defanged `[.]`      |
| IPv6     | `\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b`                                  | Abbreviated forms included                        |
| Domain   | `\b(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}\b`                                          | Exclude TLDs only; handle `hXXp`, `[.]` defanging |
| URL      | `https?://[^\s<>"']+`                                                           | Handle defanged `hxxp[s]://`                      |
| MD5      | `\b[a-fA-F0-9]{32}\b`                                                           | Exact 32 hex chars                                |
| SHA-1    | `\b[a-fA-F0-9]{40}\b`                                                           | Exact 40 hex chars                                |
| SHA-256  | `\b[a-fA-F0-9]{64}\b`                                                           | Exact 64 hex chars                                |
| CVE      | `CVE-\d{4}-\d{4,7}`                                                             | Standard CVE format                               |
| Email    | `[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}`                                | Handle `[@]` defanging                            |
| Filename | `\b[\w-]+\.(exe\|dll\|ps1\|bat\|sh\|py\|js\|docm?\|xlsm?\|pdf\|zip\|rar\|7z)\b` | Common malware extensions                         |

### 4.2 Defanging Normalization

Before regex extraction, refang input text:

| Defanged Form | Normalized |
| ------------- | ---------- |
| `hxxp://`     | `http://`  |
| `hxxps://`    | `https://` |
| `[.]`         | `.`        |
| `[@]`         | `@`        |
| `[:]`         | `:`        |
| `[://]`       | `://`      |

### 4.3 SecureBERT 2.0 NER Configuration

```
Model: ehsanaghaei/SecureBERT 2.0
Task: Token classification (NER)
Precision: FP32
Max Sequence Length: 512 tokens
Entity Types:
  - MALWARE   (e.g., "Emotet", "TrickBot", "Cobalt Strike")
  - APT_GROUP (e.g., "APT29", "Lazarus Group", "FIN7")
  - TOOL      (e.g., "Mimikatz", "BloodHound", "Metasploit")
  - PRODUCT   (e.g., "Windows 10", "Apache Log4j", "Exchange Server")
  - VENDOR    (e.g., "Microsoft", "Cisco", "Fortinet")

Confidence Threshold: 0.7
    → Entities below 0.7 are discarded
    → Entities between 0.7-0.85 flagged as "needs_review"
    → Entities above 0.85 auto-accepted
```

### 4.4 mDeBERTa Zero-Shot Configuration

```
Model: MoritzLaurer/mDeBERTa-v3-base-xnli
Task: Zero-shot-classification
Precision: FP32
Hypothesis Template: "This article is about {}"

Categories (candidate labels):
  - Ransomware
  - APT
  - Phishing
  - Vulnerability
  - DDoS
  - Data Breach
  - Supply Chain
  - Malware
  - Other

Multi-label: True (article can have multiple tags)
Confidence Threshold: 0.5
    → Tags below 0.5 are discarded
    → Top-3 tags stored per article
```

### 4.5 IOC Whitelist

Maintain a configurable whitelist to suppress false positives:

```
Domains: google.com, microsoft.com, github.com, example.com, localhost
IPs: 127.0.0.1, 0.0.0.0, 8.8.8.8, 8.8.4.4, 1.1.1.1
Emails: *@example.com, *@test.com
```

Whitelisted IOCs are stored with `is_whitelisted = TRUE` for transparency but excluded from default API responses.

### 4.6 Context Extraction

For each IOC, capture the surrounding sentence (~200 chars) for analyst review:

```python
def extract_context(text: str, match_start: int, match_end: int, window: int = 100) -> str:
    start = max(0, match_start - window)
    end = min(len(text), match_end + window)
    return text[start:end].strip()
```

---

## 5. Dependencies

| Dependency            | Purpose                          |
| --------------------- | -------------------------------- |
| PostgreSQL            | IOCs, entities, tags storage     |
| SecureBERT 2.0            | Cyber NER (malware, APT, tools)  |
| mDeBERTa-v3-base-xnli | Zero-shot article classification |
| Python `re`           | Regex IOC extraction             |
| torch / transformers  | Model inference                  |

---

## 6. Testing Strategy

| Test                    | Type        | Description                                   |
| ----------------------- | ----------- | --------------------------------------------- |
| IPv4 extraction         | Unit        | Correct IPs from real article samples         |
| Defanging               | Unit        | `hxxp[:]//evil[.]com` → correct URL           |
| MD5/SHA detection       | Unit        | Known hashes detected, hex strings excluded   |
| CVE extraction          | Unit        | `CVE-2024-12345` extracted correctly          |
| Filename extraction     | Unit        | `malware.exe` detected, `readme.txt` excluded |
| Deduplication           | Unit        | Same IOC in article stored once               |
| Whitelist filtering     | Unit        | `google.com` stored but flagged               |
| SecureBERT 2.0 NER          | Unit        | Known malware names extracted ≥ 0.7           |
| SecureBERT 2.0 low conf     | Unit        | Entities < 0.7 discarded                      |
| mDeBERTa classification | Unit        | Ransomware article → "Ransomware" tag         |
| Multi-label             | Unit        | Article with phishing+malware gets both tags  |
| End-to-end              | Integration | Article → all IOCs + entities + tags stored   |

---

## 7. Acceptance Criteria

- [ ] All 10 IOC types correctly extracted from test articles
- [ ] Defanged indicators normalized before extraction
- [ ] SecureBERT 2.0 NER extracts named entities with confidence ≥ 0.7
- [ ] mDeBERTa classifies articles into categories with confidence ≥ 0.5
- [ ] IOCs deduplicated per article (unique value + type)
- [ ] Whitelist suppresses known benign indicators
- [ ] Context (surrounding text) stored per IOC
- [ ] API returns paginated, filterable IOC lists
- [ ] Article-level IOC count exposed in article detail endpoint
- [ ] Extraction confidence and model version tracked per record


