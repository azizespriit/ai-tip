# Feature: Remediation Generation

> **Module:** `remediation`  
> **API Prefix:** `/api/v1/remediations`  
> **LLM Required:** Yes � Qwen3-4B-Instruct via Ollama  
> **Priority:** P1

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

LLM-powered remediation generation that produces actionable security guidance based on structured evidence (CVEs, IOCs, MITRE techniques, matched assets). Uses Qwen3-4B-Instruct via Ollama with a carefully constrained prompt to suppress hallucination. Output is organized into 4 sections (sized for 4B capacity). Results are cached in Redis (24h) and persisted in PostgreSQL. Analysts can edit generated remediations.

This feature depends on:

- [04_CTI_PIPELINE.md](04_CTI_PIPELINE.md) � for enriched articles
- [05_IOC_EXTRACTION.md](05_IOC_EXTRACTION.md) � for IOC data
- [06_SCORING_ENGINE.md](06_SCORING_ENGINE.md) � for scores and explanation

---

## 2. Functional Requirements

| ID        | Requirement                                                         | Priority |
| --------- | ------------------------------------------------------------------- | -------- |
| FR-REM-01 | Generate structured remediation from article evidence               | P1       |
| FR-REM-02 | Reference NIST SP 800-53 Rev. 5, CIS Controls v8, MITRE Mitigations | P1       |
| FR-REM-03 | Cache results in Redis (24h TTL)                                    | P1       |
| FR-REM-04 | Persist all generations in PostgreSQL                               | P1       |
| FR-REM-05 | Analyst can edit/annotate generated remediation                     | P1       |
| FR-REM-06 | Analyst can regenerate remediation                                  | P1       |
| FR-REM-07 | Quality confidence scoring (low/medium/high)                        | P1       |
| FR-REM-08 | Track all LLM generation metadata (tokens, latency)                 | P2       |

---

## 3. Technical Design

### 3.1 Remediation Pipeline

```
Request: GET /api/v1/remediations/article/{id}
                �
                ?
        +--------------+
        � Check Redis   � ? HIT ? Return cached
        � Cache (24h)   �
        +--------------+
               � MISS
               ?
        +--------------+
        � Check DB      � ? EXISTS & fresh ? Return persisted
        � (PostgreSQL)  �
        +--------------+
               � NOT FOUND or stale
               ?
        +--------------+
        � Gather Evidence�
        � (CVEs, IOCs,  �
        �  ATT&CK, assets)
        +--------------+
               �
               ?
        +--------------+
        � Build Prompt  � ? System prompt + evidence + 1-shot example
        +--------------+
               �
               ?
        +--------------+
        � Qwen3-4B   � ? Ollama API, temp 0.3, max_tokens 1024
        � Generation    �
        +--------------+
               �
               ?
        +--------------+
        � Quality Check � ? Confidence scoring (generic advice detection)
        +--------------+
               �
               ?
        Store in DB + Cache in Redis
               �
               ?
        Return to client
```

### 3.2 API Endpoints

| Method | Path                                           | Auth     | Description                             |
| ------ | ---------------------------------------------- | -------- | --------------------------------------- |
| GET    | `/api/v1/remediations/article/{id}`            | Viewer+  | Get or generate remediation for article |
| PATCH  | `/api/v1/remediations/{id}`                    | Analyst+ | Edit remediation content                |
| POST   | `/api/v1/remediations/article/{id}/regenerate` | Analyst+ | Force regeneration (bypass cache)       |

### 3.3 Database Schema

**Table: `remediations`**

| Column           | Type        | Constraints                   |
| ---------------- | ----------- | ----------------------------- |
| id               | UUID        | PK                            |
| article_id       | UUID        | FK ? cti_articles, CASCADE    |
| user_id          | UUID        | FK ? users, CASCADE           |
| content          | TEXT        | NOT NULL (generated markdown) |
| confidence       | VARCHAR(10) | CHECK IN (low, medium, high)  |
| confidence_score | FLOAT       | 0.0 � 1.0                     |
| is_edited        | BOOLEAN     | DEFAULT FALSE                 |
| edited_at        | TIMESTAMPTZ |                               |
| edited_by        | UUID        | FK ? users                    |
| generation_id    | UUID        | FK ? llm_generations          |
| created_at       | TIMESTAMPTZ | DEFAULT NOW()                 |
| updated_at       | TIMESTAMPTZ | DEFAULT NOW()                 |
| UNIQUE           |             | (article_id, user_id)         |

**Table: `llm_generations`**

| Column            | Type         | Constraints                                              |
| ----------------- | ------------ | -------------------------------------------------------- |
| id                | UUID         | PK                                                       |
| task_type         | VARCHAR(30)  | NOT NULL (remediation, architecture, chat, ticket_draft) |
| model_name        | VARCHAR(100) | NOT NULL (qwen3:4b-instruct-q4_K_M)                    |
| prompt_tokens     | INTEGER      |                                                          |
| completion_tokens | INTEGER      |                                                          |
| total_tokens      | INTEGER      |                                                          |
| latency_ms        | INTEGER      |                                                          |
| temperature       | FLOAT        |                                                          |
| max_tokens        | INTEGER      |                                                          |
| input_hash        | VARCHAR(64)  | SHA-256 of prompt for dedup                              |
| created_at        | TIMESTAMPTZ  | DEFAULT NOW()                                            |

---

## 4. Implementation Details

### 4.1 Qwen3-4B Configuration for Remediation

```yaml
model: qwen3:4b-instruct-q4_K_M
temperature: 0.3
max_tokens: 1024 # Reduced from 1500 (7B) for 4B capacity
top_p: 0.9
repeat_penalty: 1.1
num_ctx: 4096
```

### 4.2 Prompt Structure

```
[System Prompt � ~200 tokens]
You are a cybersecurity remediation advisor. Generate actionable
remediation guidance using ONLY the structured evidence provided below.
Reference security frameworks (NIST SP 800-53, CIS Controls v8,
MITRE ATT&CK Mitigations) when applicable.

CRITICAL RULES:
1. Use ONLY information from the evidence section.
2. Do NOT invent CVEs, tools, or techniques not in the evidence.
3. If evidence is insufficient, state this clearly.
4. Output exactly 4 sections in the specified format.

[Evidence Block � ~600 tokens max]
## Evidence
### CVEs
{cve_list_with_cvss_and_epss}

### IOCs
{ioc_summary_by_type}

### MITRE ATT&CK Techniques
{technique_list}

### Affected Assets
{matched_assets_from_architecture}

### Threat Summary
{article_title_and_excerpt}

[1-Shot Example � ~150 tokens]
## Example Output
### Immediate Actions
- Block IOCs at firewall: 192.168.1.100 (C2 server) [CIS Control 13.4]
- Patch CVE-2024-1234 on affected Apache servers [NIST SI-2]

### Hardening Recommendations
- Enable MFA for admin accounts [NIST IA-2, CIS Control 6.3]

### Detection Rules
- Monitor for T1566 indicators in email logs [MITRE D3FEND]

### References
- NIST SI-2, CIS 7.1, MITRE M1051

[User Prompt]
Generate remediation for the above evidence. Follow the 4-section
format exactly. Be specific and actionable.
```

**Total prompt budget: ~1000 tokens** (leaving ~1024 for completion within 4096 context)

### 4.3 Output Format (4 Sections � 4B Optimized)

| Section                   | Description                                    | Approx Tokens |
| ------------------------- | ---------------------------------------------- | ------------- |
| Immediate Actions         | Block IOCs, apply patches, isolate assets      | ~300          |
| Hardening Recommendations | Long-term controls, configuration changes      | ~300          |
| Detection Rules           | Monitoring queries, SIEM rules, alert triggers | ~200          |
| References                | NIST/CIS/MITRE control IDs referenced          | ~100          |

> **Note:** Reduced from 6 sections (7B) to 4 sections to fit 4B output capacity. Merged "Executive Summary" into "Immediate Actions" and "Short-Term Hardening" + "Long-Term Recommendations" into "Hardening Recommendations".

### 4.4 Confidence Scoring

Post-generation quality assessment (deterministic, not LLM):

```python
def compute_confidence(text: str, evidence: dict) -> tuple[str, float]:
    score = 0.4  # Base for 4B (lowered from 0.5 for 7B)

    # Positive signals
    if has_control_ids(text):           # NIST/CIS IDs found
        score += 0.2
    if references_evidence_cves(text, evidence):  # Mentions actual CVEs
        score += 0.15
    if references_evidence_iocs(text, evidence):  # Mentions actual IOCs
        score += 0.1

    # Negative signals
    if contains_generic_advice(text):   # "keep software updated" etc.
        score -= 0.15
    if contains_hallucinated_cves(text, evidence):  # CVEs not in evidence
        score -= 0.3

    score = max(0.0, min(1.0, score))

    if score >= 0.7:
        return ("high", score)
    elif score >= 0.5:
        return ("medium", score)
    else:
        return ("low", score)   # Flag for manual review
```

### 4.5 Caching Strategy

**Layer 1: Redis (hot cache)**

```
Key:   remediation:{article_id}:{user_id}
Value: JSON serialized remediation
TTL:   86400 seconds (24 hours)
```

**Layer 2: PostgreSQL (permanent)**

- All generations persisted regardless of cache
- Analyst edits update DB and invalidate Redis key
- Regeneration creates new `llm_generations` row + updates `remediations`

### 4.6 Analyst Editing

```
PATCH /api/v1/remediations/{id}
Body: { "content": "... edited markdown ..." }

? Sets is_edited = TRUE
? Sets edited_at = NOW()
? Sets edited_by = current_user.id
? Invalidates Redis cache key
? Original generation preserved in llm_generations table
```

---

## 5. Dependencies

| Dependency                   | Purpose                            |
| ---------------------------- | ---------------------------------- |
| Qwen3-4B-Instruct (Ollama) | Remediation text generation        |
| PostgreSQL                   | Remediations + LLM generation logs |
| Redis                        | 24h hot cache                      |
| Enriched articles            | CVEs, IOCs, ATT&CK data            |
| Architecture profile         | Matched assets for targeted advice |
| Scoring engine               | Severity for prioritization        |

---

## 6. Testing Strategy

| Test                        | Type        | Description                                      |
| --------------------------- | ----------- | ------------------------------------------------ |
| Evidence gathering          | Unit        | All CVEs/IOCs/techniques collected from article  |
| Prompt construction         | Unit        | Total prompt within ~1000 token budget           |
| Redis cache hit             | Unit        | Cached response returned, no LLM call            |
| Redis cache miss ? generate | Integration | LLM called, result cached + persisted            |
| Regeneration                | Integration | Bypass cache, new generation stored              |
| Analyst edit                | Unit        | `is_edited` flag set, cache invalidated          |
| Confidence: high            | Unit        | Evidence-rich output ? high confidence           |
| Confidence: low             | Unit        | Generic advice ? low confidence                  |
| Hallucination detection     | Unit        | Mentions CVE not in evidence ? penalty           |
| No evidence available       | Unit        | Graceful fallback message                        |
| LLM timeout                 | Unit        | Returns error, article flagged for retry         |
| Generation metadata         | Unit        | Tokens, latency, model logged in llm_generations |

---

## 7. Acceptance Criteria

- [ ] Remediation generated from structured evidence (no hallucination)
- [ ] Output follows 4-section format (Immediate Actions, Hardening, Detection, References)
- [ ] Security framework references (NIST/CIS/MITRE) included
- [ ] Confidence scored as low/medium/high with numeric score
- [ ] Low confidence flagged for analyst review
- [ ] Redis cache prevents redundant LLM calls (24h TTL)
- [ ] All generations logged with token count and latency
- [ ] Analysts can edit generated content (edit flag preserved)
- [ ] Regeneration creates fresh output (bypasses cache)
- [ ] Prompt stays within ~1000 token budget for 4B context window

