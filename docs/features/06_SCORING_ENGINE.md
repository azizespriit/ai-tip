# Feature: Scoring Engine

> **Module:** `scoring`  
> **API Prefix:** `/api/v1/scoring`  
> **LLM Required:** No (deterministic Python calculations + template explanations)  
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

Deterministic, LLM-free scoring engine that computes two independent scores per CTI article against a user's uploaded architecture profile: **Relevance Score** (how closely the threat matches the organization's infrastructure) and **Risk Score** (how dangerous the threat is regardless of architecture). Each score is 0�100. The combined severity determines alerting and ticket auto-creation thresholds.

This feature depends on:

- [02_ARCHITECTURE_UPLOAD.md](02_ARCHITECTURE_UPLOAD.md) � for architecture profile
- [04_CTI_PIPELINE.md](04_CTI_PIPELINE.md) � for enriched articles
- [05_IOC_EXTRACTION.md](05_IOC_EXTRACTION.md) � for IOC data

---

## 2. Functional Requirements

| ID       | Requirement                                                | Priority |
| -------- | ---------------------------------------------------------- | -------- |
| FR-SC-01 | Compute relevance score (0�100) per article � architecture | P0       |
| FR-SC-02 | Compute risk score (0�100) per article                     | P0       |
| FR-SC-03 | Derive severity band from max(relevance, risk)             | P0       |
| FR-SC-04 | Generate template-based score explanation (no LLM)         | P0       |
| FR-SC-05 | Re-score all articles when architecture is re-uploaded     | P0       |
| FR-SC-06 | Handle missing data gracefully (normalize scores)          | P0       |
| FR-SC-07 | Store individual component breakdowns                      | P1       |
| FR-SC-08 | Expose score history for trend analysis                    | P2       |

---

## 3. Technical Design

### 3.1 Scoring Flow

```
CTI Article (enriched)                Architecture Profile
       �                                       �
       +---------------------------------------+
                      �
              +-------?-------+
              �  Scoring Engine �
              +---------------+
                      �
         +------------+------------+
         ?            ?            ?
   Relevance Score  Risk Score  Archit. Matches
     (0�100)        (0�100)      (detail list)
         �            �            �
         +------------+------------+
                      �
                      ?
              Severity Band
       (LOW | MEDIUM | HIGH | CRITICAL)
                      �
                      ?
         Template-based Explanation
                      �
                      ?
         Store in threat_scores table
```

### 3.2 API Endpoints

| Method | Path                           | Auth    | Description                       |
| ------ | ------------------------------ | ------- | --------------------------------- |
| GET    | `/api/v1/scoring/article/{id}` | Viewer+ | Get scores for a specific article |
| GET    | `/api/v1/scoring/batch`        | Viewer+ | Get scores for multiple articles  |
| POST   | `/api/v1/scoring/recalculate`  | Admin   | Trigger full re-scoring           |
| GET    | `/api/v1/scoring/distribution` | Viewer+ | Score distribution statistics     |

### 3.3 Database Schema

**Table: `threat_scores`**

| Column            | Type        | Constraints                            |
| ----------------- | ----------- | -------------------------------------- |
| id                | UUID        | PK                                     |
| article_id        | UUID        | FK ? cti_articles, CASCADE             |
| user_id           | UUID        | FK ? users, CASCADE                    |
| relevance_score   | FLOAT       | NOT NULL, CHECK 0�100                  |
| risk_score        | FLOAT       | NOT NULL, CHECK 0�100                  |
| severity          | VARCHAR(10) | CHECK IN (low, medium, high, critical) |
| relevance_details | JSONB       | Component breakdown                    |
| risk_details      | JSONB       | Component breakdown                    |
| explanation       | TEXT        | Template-generated explanation         |
| scored_at         | TIMESTAMPTZ | DEFAULT NOW()                          |
| UNIQUE            |             | (article_id, user_id)                  |

**Table: `architecture_matches`**

| Column            | Type         | Constraints                                                     |
| ----------------- | ------------ | --------------------------------------------------------------- |
| id                | UUID         | PK                                                              |
| score_id          | UUID         | FK ? threat_scores, CASCADE                                     |
| asset_name        | VARCHAR(255) | NOT NULL                                                        |
| match_type        | VARCHAR(30)  | (cpe_exact, product_name, service_match, vendor_match, keyword) |
| match_confidence  | FLOAT        | 0.0 � 1.0                                                       |
| article_reference | TEXT         | Matched text from article                                       |

---

## 4. Implementation Details

### 4.1 Relevance Score Components (0�100)

| Component            | Max Points | Logic                                                                          |
| -------------------- | ---------- | ------------------------------------------------------------------------------ |
| Product Match        | 25         | CPE exact match = 25, product name substring = 15, vendor match = 10           |
| Service Match        | 15         | Article mentions services from architecture zones                              |
| Zone Match           | 15         | Threat targets zone types (DMZ, internal, cloud) present in profile            |
| ATT&CK TTP Match     | 10         | Overlapping MITRE techniques between article and known attack surface          |
| Semantic Similarity  | 15         | Cosine similarity between article embedding and architecture profile embedding |
| Critical Asset Match | 20         | Threat targets assets marked critical in architecture profile                  |

**Total possible: 100 points**

### 4.2 Risk Score Components (0�100)

| Component           | Max Points | Logic                                                                     |
| ------------------- | ---------- | ------------------------------------------------------------------------- |
| KEV Listed          | 25         | Article CVE is in CISA KEV catalog = 25                                   |
| EPSS High           | 20         | EPSS probability: =0.5 = 20, =0.3 = 15, =0.1 = 10, <0.1 = 5               |
| Source Trust        | 15         | Source trust_level: high = 15, medium = 10, low = 5                       |
| Active Exploitation | 15         | Evidence of active exploitation in article text = 15                      |
| IOC Richness        | 10         | =5 IOCs = 10, =3 = 7, =1 = 4, 0 = 0                                       |
| Asset Criticality   | 15         | Matched assets criticality: critical = 15, high = 12, medium = 8, low = 4 |

**Total possible: 100 points**

### 4.3 Missing Data Normalization

When some components cannot be evaluated (e.g., no architecture uploaded, no CVEs in article):

```
normalized_score = (raw_total / max_achievable_with_available_data) � 100
```

Example: Article has no CVEs ? KEV Listed (25) and EPSS High (20) are unavailable.

- `max_achievable` = 100 - 25 - 20 = 55
- If raw_total from remaining components = 35
- `normalized_score` = (35 / 55) � 100 = 63.6

### 4.4 Severity Bands

| Range    | Severity | Action                             |
| -------- | -------- | ---------------------------------- |
| 0 � 39   | LOW      | Informational, no automatic action |
| 40 � 69  | MEDIUM   | Analyst review recommended         |
| 70 � 84  | HIGH     | Ticket auto-created (72h SLA)      |
| 85 � 100 | CRITICAL | Ticket auto-created (24h SLA)      |

**Combined severity** = severity of `max(relevance_score, risk_score)`

### 4.5 Architecture Matching Strategy

Match priority (highest to lowest confidence):

1. **CPE Exact** (1.0): Article CVEs' CPE strings exactly match architecture asset CPEs
2. **Product Name** (0.8): Article mentions product name from architecture profile
3. **Service Match** (0.6): Article references running services (e.g., "Apache", "nginx")
4. **Vendor Match** (0.5): Article mentions vendor name
5. **Keyword Match** (0.3): General terms from architecture profile appear in article

### 4.6 Template-Based Explanation

No LLM call � deterministic string interpolation:

```python
EXPLANATION_TEMPLATE = """
## Relevance Analysis (Score: {relevance_score}/100)
{relevance_components}

## Risk Analysis (Score: {risk_score}/100)
{risk_components}

## Severity: {severity}
{severity_rationale}

## Matched Assets
{matched_assets_list}
"""

COMPONENT_TEMPLATE = "- **{name}** ({points}/{max} pts): {reason}"
```

Example output:

```
## Relevance Analysis (Score: 78/100)
- **Product Match** (25/25 pts): Exact CPE match for Apache HTTP Server 2.4.51
- **Service Match** (15/15 pts): HTTP service in DMZ zone matches threat target
- **Zone Match** (15/15 pts): DMZ zone is targeted by this threat
- **Semantic Similarity** (8/15 pts): 0.53 cosine similarity with architecture profile
- **Critical Asset Match** (15/20 pts): 3 of 4 matched assets are critical

## Risk Analysis (Score: 85/100)
- **KEV Listed** (25/25 pts): CVE-2024-12345 is in CISA KEV catalog
- **EPSS High** (20/20 pts): EPSS probability 0.72 (=0.5)
- **Source Trust** (15/15 pts): High-trust source (US-CERT)
- **Active Exploitation** (15/15 pts): Article confirms active exploitation in the wild
- **IOC Richness** (10/10 pts): 7 IOCs extracted

## Severity: CRITICAL
Risk score 85 exceeds critical threshold (=85). Immediate action recommended.
```

### 4.7 Cache Invalidation

On architecture re-upload:

1. Mark all existing `threat_scores` for that user as stale
2. Enqueue Celery task `recalculate_all_scores(user_id)`
3. Process in batches of 50 articles
4. New scores replace old ones (UPSERT on `article_id + user_id`)

---

## 5. Dependencies

| Dependency           | Purpose                                |
| -------------------- | -------------------------------------- |
| PostgreSQL           | Scores, matches, breakdowns            |
| Qdrant               | Cosine similarity (semantic component) |
| Architecture profile | Required for relevance scoring         |
| Enriched articles    | CVEs, IOCs, ATT&CK techniques          |
| Celery               | Async batch re-scoring                 |

---

## 6. Testing Strategy

| Test                       | Type        | Description                                     |
| -------------------------- | ----------- | ----------------------------------------------- |
| Product match (CPE exact)  | Unit        | Known CPE ? 25 points                           |
| Product match (name)       | Unit        | Product name substring ? 15 points              |
| EPSS scoring               | Unit        | 0.5 prob ? 20 pts, 0.3 ? 15 pts                 |
| KEV flag                   | Unit        | KEV-listed CVE ? 25 points                      |
| Missing data normalization | Unit        | Score correctly scaled when data absent         |
| Severity mapping           | Unit        | 85 ? CRITICAL, 70 ? HIGH, 40 ? MEDIUM, 20 ? LOW |
| Template explanation       | Unit        | All components appear in output                 |
| Architecture re-upload     | Integration | All scores recalculated correctly               |
| No architecture uploaded   | Unit        | Relevance = 0, risk still calculated            |
| Full scoring pipeline      | Integration | Enriched article ? complete score + explanation |
| Batch scoring              | Integration | 50 articles scored without errors               |
| Score idempotency          | Unit        | Same inputs ? same score every time             |

---

## 7. Acceptance Criteria

- [ ] Relevance score computed with 6 components (0�100)
- [ ] Risk score computed with 6 components (0�100)
- [ ] Severity correctly derived from max(relevance, risk)
- [ ] Missing data normalized � no artificial inflation or deflation
- [ ] Template explanations include all contributing components
- [ ] Architecture matches stored with confidence and match type
- [ ] Scores recalculated on architecture re-upload
- [ ] Scores are deterministic (same input ? same output)
- [ ] HIGH/CRITICAL severity triggers downstream ticket creation
- [ ] API returns scores with full component breakdown

