# Feature: Architecture Upload & Profiling

> **Module:** `architecture`  
> **API Prefix:** `/api/v1/architecture`  
> **LLM Required:** Yes � Qwen3-4B-Instruct (profile extraction)  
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

Handles infrastructure document upload (PDF/DOCX/TXT), text extraction, LLM-based structured profile extraction (zones, assets, services), semantic chunking, and Qdrant embedding for downstream RAG. This module is the **central context provider** � the extracted architecture profile drives scoring, remediation, and chatbot relevance across the entire platform.

---

## 2. Functional Requirements

| ID         | Requirement                                                                                | Priority |
| ---------- | ------------------------------------------------------------------------------------------ | -------- |
| FR-ARCH-01 | Accept PDF, DOCX, TXT uploads (max 20 MB)                                                  | P0       |
| FR-ARCH-02 | Validate file type via magic bytes (not just extension)                                    | P0       |
| FR-ARCH-03 | Extract raw text from uploaded document                                                    | P0       |
| FR-ARCH-04 | LLM extracts structured profile (zones, assets, services) as JSON                          | P0       |
| FR-ARCH-05 | Chunk document text for RAG embedding                                                      | P0       |
| FR-ARCH-06 | Embed chunks via BGE-M3 ? Qdrant (per-user collection)                                     | P0       |
| FR-ARCH-07 | Track processing status (uploaded ? extracting ? analyzing ? embedding ? completed/failed) | P0       |
| FR-ARCH-08 | One architecture per user (latest replaces previous)                                       | P0       |
| FR-ARCH-09 | Store profile as JSONB in PostgreSQL for fast access                                       | P0       |
| FR-ARCH-10 | Graceful partial success if profile extraction fails but chunks succeed                    | P1       |

---

## 3. Technical Design

### 3.1 Processing Pipeline

```
User Upload (PDF/DOCX/TXT, max 20 MB)
  �
  ?
API Validation
  +-- Magic-byte check (file type)
  +-- Size check (= 20 MB)
  +-- MIME whitelist (application/pdf, application/vnd.openxmlformats-officedocument.wordprocessingml.document, text/plain)
  +-- UUID rename (prevent path traversal)
  +-- Save to uploads/{user_id}/{uuid}.{ext}
  �
  ?
Dramatiq Actor Chain (async)
  �
  +-- Stage 1: Text Extraction
  �   +-- PDF ? PyMuPDF (fitz) � extract text per page
  �   +-- DOCX ? python-docx � paragraphs + tables
  �   +-- TXT ? UTF-8 read
  �   +-- Store raw_text in architecture_documents
  �
  +-- Stage 2: LLM Profile Extraction (Qwen3-4B-Instruct)
  �   +-- Send raw text + few-shot JSON prompt ? Ollama
  �   +-- Parse response as ArchitectureProfile (Pydantic)
  �   +-- Retry up to 5 times with regex fallback JSON parser
  �   +-- On success: store in architecture_profiles (JSONB)
  �   +-- On failure: mark as partial, continue to embedding
  �   +-- Store extracted zones/assets/services in normalized tables
  �
  +-- Stage 3: Semantic Chunking
  �   +-- RecursiveCharacterTextSplitter (512 tokens, 64 overlap)
  �   +-- Attach metadata: section_title, page_number, chunk_index
  �   +-- Store chunks in architecture_chunks table
  �
  +-- Stage 4: Embedding & Qdrant Upsert
      +-- BGE-M3 encode each chunk ? 1024-dim vector
      +-- Upsert to Qdrant collection: arch_{user_id}
      +-- Payload: text, chunk_idx, section, page, zone, asset, document_id
      +-- Delete old collection if re-upload
```

### 3.2 API Endpoints

| Method | Path                                   | Auth     | Request        | Response                                                      |
| ------ | -------------------------------------- | -------- | -------------- | ------------------------------------------------------------- |
| POST   | `/api/v1/architecture/upload`          | Analyst+ | Multipart file | `202 { document_id, status: "uploaded" }`                     |
| GET    | `/api/v1/architecture/status/{doc_id}` | Analyst+ | �              | `200 { status, progress, error_message }`                     |
| GET    | `/api/v1/architecture/profile`         | Analyst+ | �              | `200 { profile_json, zones, assets }`                         |
| DELETE | `/api/v1/architecture`                 | Analyst+ | �              | `200 { message }` (deletes doc + profile + Qdrant collection) |

### 3.3 Database Schema

**Table: `architecture_documents`**

| Column             | Type         | Constraints                                                              |
| ------------------ | ------------ | ------------------------------------------------------------------------ |
| id                 | UUID         | PK                                                                       |
| user_id            | UUID         | FK ? users, UNIQUE (one per user)                                        |
| original_filename  | VARCHAR(255) | NOT NULL                                                                 |
| file_path          | VARCHAR(512) | NOT NULL                                                                 |
| file_hash          | VARCHAR(64)  | NOT NULL (SHA-256)                                                       |
| file_size_bytes    | INTEGER      | NOT NULL                                                                 |
| mime_type          | VARCHAR(100) | NOT NULL                                                                 |
| raw_text           | TEXT         | Extracted text                                                           |
| status             | VARCHAR(20)  | CHECK IN (uploaded, extracting, analyzing, embedding, completed, failed) |
| error_message      | TEXT         | Error details if failed                                                  |
| profile_confidence | FLOAT        | LLM extraction confidence                                                |
| created_at         | TIMESTAMPTZ  | DEFAULT NOW()                                                            |
| updated_at         | TIMESTAMPTZ  | DEFAULT NOW()                                                            |

**Table: `architecture_profiles`**

| Column       | Type        | Constraints                                    |
| ------------ | ----------- | ---------------------------------------------- |
| id           | UUID        | PK                                             |
| document_id  | UUID        | FK ? architecture_documents, ON DELETE CASCADE |
| user_id      | UUID        | FK ? users, UNIQUE                             |
| profile_json | JSONB       | NOT NULL (full ArchitectureProfile)            |
| version      | INTEGER     | DEFAULT 1                                      |
| created_at   | TIMESTAMPTZ | DEFAULT NOW()                                  |

**Table: `architecture_zones`**

| Column      | Type         | Constraints                                        |
| ----------- | ------------ | -------------------------------------------------- |
| id          | UUID         | PK                                                 |
| profile_id  | UUID         | FK ? architecture_profiles, CASCADE                |
| zone_name   | VARCHAR(255) | NOT NULL                                           |
| zone_type   | VARCHAR(50)  | CHECK IN (dmz, internal, cloud, iot, scada, other) |
| description | TEXT         |                                                    |

**Table: `architecture_assets`**

| Column           | Type         | Constraints                                            |
| ---------------- | ------------ | ------------------------------------------------------ |
| id               | UUID         | PK                                                     |
| zone_id          | UUID         | FK ? architecture_zones, CASCADE                       |
| asset_name       | VARCHAR(255) | NOT NULL                                               |
| asset_type       | VARCHAR(50)  | NOT NULL                                               |
| vendor           | VARCHAR(255) |                                                        |
| product          | VARCHAR(255) |                                                        |
| version          | VARCHAR(100) |                                                        |
| cpe              | VARCHAR(512) |                                                        |
| criticality      | VARCHAR(20)  | CHECK IN (critical, high, medium, low), DEFAULT medium |
| exposed_services | TEXT[]       | Array of service names                                 |

**Table: `architecture_chunks`**

| Column          | Type         | Constraints                          |
| --------------- | ------------ | ------------------------------------ |
| id              | UUID         | PK                                   |
| document_id     | UUID         | FK ? architecture_documents, CASCADE |
| chunk_index     | INTEGER      | NOT NULL                             |
| chunk_text      | TEXT         | NOT NULL                             |
| token_count     | INTEGER      | NOT NULL                             |
| section_title   | VARCHAR(255) |                                      |
| page_number     | INTEGER      |                                      |
| qdrant_point_id | VARCHAR(64)  | Reference to Qdrant point            |
| created_at      | TIMESTAMPTZ  | DEFAULT NOW()                        |

### 3.4 ML Models Used

| Model               | Task                      | Parameters                           |
| ------------------- | ------------------------- | ------------------------------------ |
| Qwen3-4B-Instruct | Profile extraction (JSON) | temp 0.2, max_tokens 1500, retries 5 |
| BAAI/bge-m3         | Chunk embedding           | 1024-dim, FP16                       |

---

## 4. Implementation Details

### 4.1 Architecture Profile Schema (LLM Output)

The LLM must produce JSON matching this Pydantic schema:

```python
class ArchitectureService(BaseModel):
    name: str
    protocol: str | None = None
    port: int | None = None
    is_exposed: bool = False

class ArchitectureAsset(BaseModel):
    name: str
    type: str               # server, firewall, SIEM, endpoint, web_app, database, VPN, AD, IDS_IPS, proxy, LB
    vendor: str | None = None
    product: str | None = None
    os: str | None = None
    version: str | None = None
    criticality: str = "medium"  # low, medium, high, critical
    internet_facing: bool = False
    services: list[ArchitectureService] = []

class ArchitectureZone(BaseModel):
    name: str
    type: str               # dmz, internal, cloud, iot, scada, other
    description: str | None = None
    assets: list[ArchitectureAsset] = []

class ArchitectureProfile(BaseModel):
    organization_name: str | None = None
    architecture_summary: str | None = None
    technologies: list[str] = []
    security_controls: list[str] = []
    network_segmentation_notes: str | None = None
    zones: list[ArchitectureZone] = []
```

### 4.2 LLM Prompt Template (Profile Extraction)

```
System: You are a cybersecurity architecture analyst. Extract structured information from the
provided architecture document. Return ONLY valid JSON matching the schema below. Do not
add explanation or commentary.

Schema:
{
  "organization_name": "string or null",
  "architecture_summary": "1-2 sentence summary",
  "technologies": ["list of technologies mentioned"],
  "security_controls": ["list of security controls mentioned"],
  "network_segmentation_notes": "string or null",
  "zones": [
    {
      "name": "zone name",
      "type": "dmz|internal|cloud|iot|scada|other",
      "description": "brief description",
      "assets": [
        {
          "name": "asset name",
          "type": "server|firewall|SIEM|endpoint|web_app|database|VPN|AD|IDS_IPS|proxy|LB",
          "vendor": "vendor or null",
          "product": "product or null",
          "os": "OS or null",
          "version": "version or null",
          "criticality": "low|medium|high|critical",
          "internet_facing": false,
          "services": [
            { "name": "service", "protocol": "TCP/UDP", "port": 443, "is_exposed": true }
          ]
        }
      ]
    }
  ]
}

Example output for a simple architecture:
{
  "organization_name": "Acme Corp",
  "architecture_summary": "Small enterprise with DMZ and internal LAN",
  "technologies": ["Apache", "Active Directory", "ELK"],
  "security_controls": ["Firewall", "IDS"],
  "zones": [
    {
      "name": "DMZ",
      "type": "dmz",
      "assets": [
        {
          "name": "Web Server",
          "type": "web_app",
          "product": "Apache",
          "version": "2.4",
          "criticality": "high",
          "internet_facing": true,
          "services": [{"name": "HTTPS", "protocol": "TCP", "port": 443, "is_exposed": true}]
        }
      ]
    }
  ]
}

User: Extract the architecture profile from this document:
---
{document_text}
---
```

**Parameters:** temperature 0.2, max_tokens 1500, retries 5

### 4.3 JSON Fallback Parser

When Qwen3-4B returns malformed JSON (common with smaller models), apply this fallback chain:

1. **Direct parse:** `json.loads(response)`
2. **Strip markdown:** Remove ` ```json ` and ` ``` ` wrappers, retry parse
3. **Regex extraction:** Find first `{...}` block using brace-matching regex
4. **Partial recovery:** If JSON has trailing truncation, attempt to close open braces/brackets
5. **Give up:** Mark profile as failed, continue with chunk embedding only

### 4.4 Chunking Strategy

- **Splitter:** LangChain `RecursiveCharacterTextSplitter`
- **Chunk size:** 512 tokens
- **Overlap:** 64 tokens
- **Separators:** `["\n\n", "\n", ". ", " ", ""]`
- **Metadata:** Attach section_title (from nearest heading), page_number, chunk_index

### 4.5 Qdrant Collection Management

- **Collection name:** `arch_{user_id}` (UUID, one per user)
- **Vector size:** 1024 (BGE-M3 dense)
- **Distance:** Cosine
- **On re-upload:** Delete entire collection ? recreate ? upsert new chunks
- **Payload fields:** text, chunk_idx, section, page, zone, asset, document_id

### 4.6 Error Handling

| Scenario                                   | Handling                                             |
| ------------------------------------------ | ---------------------------------------------------- |
| Invalid file type (magic bytes)            | 400 Bad Request, reject upload                       |
| File too large (> 20 MB)                   | 413 Payload Too Large                                |
| Text extraction fails (corrupt PDF)        | Mark failed, return error message                    |
| LLM profile extraction fails (all retries) | Store partial result (raw text + chunks), no profile |
| Embedding fails                            | Retry 3 times, then mark failed                      |
| Qdrant unavailable                         | Mark as failed, allow manual retry                   |

---

## 5. Dependencies

| Dependency           | Purpose                                            |
| -------------------- | -------------------------------------------------- |
| PostgreSQL           | Document metadata, profiles, zones, assets, chunks |
| Qdrant               | Vector storage for architecture chunks             |
| Ollama (Qwen3-4B)  | Profile extraction from unstructured text          |
| Dramatiq             | Async processing pipeline                          |
| PyMuPDF (fitz)       | PDF text extraction                                |
| python-docx          | DOCX text extraction                               |
| LangChain            | RecursiveCharacterTextSplitter                     |
| BGE-M3 (HuggingFace) | Chunk embedding                                    |
| python-magic         | Magic-byte file validation                         |

---

## 6. Testing Strategy

| Test                          | Type        | Description                                         |
| ----------------------------- | ----------- | --------------------------------------------------- |
| Upload valid PDF              | Integration | Returns 202, task queued                            |
| Upload invalid file type      | Unit        | Returns 400 (magic byte check)                      |
| Upload oversized file         | Unit        | Returns 413                                         |
| Text extraction (PDF)         | Unit        | Extracts text correctly from test PDF               |
| Text extraction (DOCX)        | Unit        | Extracts paragraphs + tables                        |
| Profile JSON parsing          | Unit        | Valid JSON passes Pydantic validation               |
| JSON fallback parser          | Unit        | Recovers from markdown-wrapped JSON, truncated JSON |
| Chunking output               | Unit        | Chunks have correct size, overlap, metadata         |
| Re-upload replaces old        | Integration | Old profile + Qdrant collection deleted             |
| LLM failure ? partial success | Integration | Chunks embedded even if profile fails               |

---

## 7. Acceptance Criteria

- [ ] Users can upload PDF/DOCX/TXT files up to 20 MB
- [ ] File type validated via magic bytes (not just extension)
- [ ] Raw text extracted and stored in database
- [ ] LLM extracts structured profile (zones, assets, services) as valid JSON
- [ ] Profile stored as JSONB in `architecture_profiles` table
- [ ] Zones and assets stored in normalized tables
- [ ] Document chunked (512 tokens, 64 overlap) and embedded in Qdrant
- [ ] Processing status trackable via GET endpoint
- [ ] Re-upload correctly replaces previous architecture
- [ ] Partial success possible (chunks without profile)
- [ ] Fallback JSON parser handles Qwen3-4B malformed output

