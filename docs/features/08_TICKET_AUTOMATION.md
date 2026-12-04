# Feature: Ticket Automation (Trello Integration)

> **Module:** `tickets`  
> **API Prefix:** `/api/v1/tickets`  
> **LLM Required:** Yes � Qwen3-4B-Instruct for ticket draft (optional)  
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

Automatically creates Trello cards when threat articles reach HIGH or CRITICAL severity. Cards include LLM-drafted summaries (4B), severity-colored labels, auto-set due dates, and structured descriptions with IOCs, CVEs, matched assets, and recommended actions. Bidirectional status sync runs every 15 minutes via APScheduler. API keys are encrypted at rest with Fernet symmetric encryption.

This feature depends on:

- [06_SCORING_ENGINE.md](06_SCORING_ENGINE.md) � severity threshold triggers
- [07_REMEDIATION.md](07_REMEDIATION.md) � remediation content for card description

---

## 2. Functional Requirements

| ID       | Requirement                                                      | Priority |
| -------- | ---------------------------------------------------------------- | -------- |
| FR-TK-01 | Auto-create Trello card on HIGH/CRITICAL severity                | P1       |
| FR-TK-02 | Ticket includes severity label, due date, structured description | P1       |
| FR-TK-03 | Idempotent creation (no duplicate cards per article+user)        | P1       |
| FR-TK-04 | LLM-drafted card description (Qwen3-4B)                        | P1       |
| FR-TK-05 | Bidirectional status sync (Trello ? local, every 15 min)         | P1       |
| FR-TK-06 | Manual ticket creation for any severity                          | P1       |
| FR-TK-07 | Fernet-encrypted API keys at rest                                | P1       |
| FR-TK-08 | Circuit breaker on Trello API failures                           | P1       |
| FR-TK-09 | Ticket statistics (open, in_progress, done by severity)          | P2       |

---

## 3. Technical Design

### 3.1 Auto-Creation Flow

```
Scoring Engine
  � severity = HIGH or CRITICAL
  �
  ?
Dramatiq Actor: create_ticket
  �
  +- 1. Idempotency check
  �     SELECT FROM tickets WHERE article_id AND user_id AND provider
  �     ? EXISTS? Skip (already created)
  �
  +- 2. Check circuit breaker
  �     Redis key: circuit_breaker:trello
  �     ? OPEN? Queue as pending_sync, exit
  �
  +- 3. Gather card data
  �     +- Article title, URL, published date
  �     +- Scores (relevance, risk, severity)
  �     +- Matched assets
  �     +- Top IOCs (max 10)
  �     +- CVEs with CVSS
  �     +- Remediation summary (first section)
  �
  +- 4. LLM draft description (4B, optional)
  �     Qwen3-4B: max_tokens 512, temp 0.3
  �     Fallback: template-based if LLM fails
  �
  +- 5. Create Trello card
  �     POST /1/cards
  �     +- name: "[{severity}] {article_title}"
  �     +- desc: LLM-drafted or template description
  �     +- idList: target list ID
  �     +- idLabels: severity color label
  �     +- due: auto-calculated due date
  �
  +- 6. Store ticket in DB
        +- trello_card_id
        +- status = "open"
        +- created_at
```

### 3.2 API Endpoints

| Method | Path                          | Auth     | Description                                    |
| ------ | ----------------------------- | -------- | ---------------------------------------------- |
| GET    | `/api/v1/tickets`             | Viewer+  | List tickets (filters: status, severity, date) |
| POST   | `/api/v1/tickets`             | Analyst+ | Manual ticket creation                         |
| PATCH  | `/api/v1/tickets/{id}/status` | Analyst+ | Update local ticket status                     |
| GET    | `/api/v1/tickets/stats`       | Viewer+  | Ticket statistics by status/severity           |

### 3.3 Database Schema

**Table: `tickets`**

| Column           | Type          | Constraints                                  |
| ---------------- | ------------- | -------------------------------------------- |
| id               | UUID          | PK                                           |
| article_id       | UUID          | FK ? cti_articles, CASCADE                   |
| user_id          | UUID          | FK ? users, CASCADE                          |
| provider         | VARCHAR(20)   | CHECK IN (trello), DEFAULT 'trello'          |
| external_card_id | VARCHAR(100)  | Trello card ID                               |
| external_url     | VARCHAR(1024) | Trello card URL                              |
| title            | VARCHAR(512)  | NOT NULL                                     |
| description      | TEXT          | LLM-drafted or template                      |
| status           | VARCHAR(20)   | CHECK IN (open, in_progress, done, archived) |
| severity         | VARCHAR(10)   | CHECK IN (low, medium, high, critical)       |
| due_date         | TIMESTAMPTZ   | Auto-calculated                              |
| created_at       | TIMESTAMPTZ   | DEFAULT NOW()                                |
| updated_at       | TIMESTAMPTZ   | DEFAULT NOW()                                |
| synced_at        | TIMESTAMPTZ   | Last sync with Trello                        |
| UNIQUE           |               | (article_id, user_id, provider)              |

**Table: `integration_configs`**

| Column           | Type        | Constraints           |
| ---------------- | ----------- | --------------------- |
| id               | UUID        | PK                    |
| user_id          | UUID        | FK ? users, CASCADE   |
| provider         | VARCHAR(20) | NOT NULL              |
| config_encrypted | BYTEA       | Fernet-encrypted JSON |
| is_active        | BOOLEAN     | DEFAULT TRUE          |
| created_at       | TIMESTAMPTZ | DEFAULT NOW()         |
| updated_at       | TIMESTAMPTZ | DEFAULT NOW()         |
| UNIQUE           |             | (user_id, provider)   |

---

## 4. Implementation Details

### 4.1 Severity ? Action Matrix

| Severity | Auto-Create      | Due Date | Label Color |
| -------- | ---------------- | -------- | ----------- |
| CRITICAL | Yes              | 24 hours | Red         |
| HIGH     | Yes              | 72 hours | Orange      |
| MEDIUM   | No (manual only) | �        | Yellow      |
| LOW      | No (manual only) | �        | Green       |

### 4.2 Trello Card Structure

```
Card Name: [CRITICAL] APT29 Targets Exchange Servers via CVE-2024-XXXX

Card Description (LLM-drafted or template):
+--------------------------------------+
� ?? **Threat Summary**               �
� Brief description of the threat      �
�                                      �
� ? **Urgency**                       �
� Severity: CRITICAL | Due: 24h        �
� Relevance: 85/100 | Risk: 92/100     �
�                                      �
� ??? **Affected Assets**              �
� - Exchange Server 2019 (DMZ)         �
� - Active Directory (Internal)        �
�                                      �
� ?? **Key IOCs**                      �
� - IP: 192.168.x.x (C2)              �
� - Hash: abc123... (payload)          �
� - CVE-2024-XXXX (CVSS 9.8)          �
�                                      �
� ??? **Recommended Actions**          �
� - Patch CVE immediately              �
� - Block C2 IPs at firewall           �
�                                      �
� ?? **Score Breakdown**               �
� [Link to platform detail page]       �
+--------------------------------------+
```

### 4.3 LLM Ticket Draft (4B Configuration)

```yaml
model: qwen3:4b-instruct-q4_K_M
temperature: 0.3
max_tokens: 512 # Short card � 4B handles well
top_p: 0.9
```

**Prompt (~400 tokens):**

```
Summarize this threat for a security ticket. Use the emoji-section
format below. Be concise � max 200 words total.

Evidence:
- Title: {title}
- Severity: {severity} (Relevance {rel}/100, Risk {risk}/100)
- CVEs: {cve_list}
- IOCs: {ioc_summary}
- Assets: {asset_list}
- Top remediation: {first_remediation_action}

Format:
?? Threat Summary: (1-2 sentences)
? Urgency: (severity, due date, scores)
??? Affected Assets: (bullet list)
?? Key IOCs: (bullet list, max 5)
??? Recommended Actions: (2-3 bullets)
```

**Fallback:** If LLM fails, use a deterministic template that slots in the same data without natural language summarization.

### 4.4 Trello API Integration

```
Base URL: https://api.trello.com/1
Auth: key + token query parameters (decrypted from integration_configs)
Timeout: 30 seconds
Rate Limit: 100 requests per 10 seconds (Trello limit)

Endpoints used:
  POST /1/cards              � Create card
  GET  /1/cards/{id}         � Get card status
  PUT  /1/cards/{id}         � Update card
  GET  /1/boards/{id}/lists  � Get board lists for status mapping
  GET  /1/boards/{id}/labels � Get board labels
```

### 4.5 Status Synchronization (Bidirectional)

**APScheduler periodic task: every 15 minutes**

```
For each active ticket with Trello integration:
  1. GET /1/cards/{external_card_id}
  2. Map Trello list name ? local status:
     +- "To Do" / "Backlog"    ? open
     +- "In Progress" / "Doing" ? in_progress
     +- "Done" / "Complete"     ? done
     +- "Archived"              ? archived
  3. If status changed ? update local DB + synced_at
```

### 4.6 Credential Security (Fernet Encryption)

```python
# Encryption at write
from cryptography.fernet import Fernet

key = settings.FERNET_KEY  # 32-byte URL-safe base64 key from env
fernet = Fernet(key)

config_json = json.dumps({"api_key": "...", "token": "...", "board_id": "..."})
encrypted = fernet.encrypt(config_json.encode())
# Store encrypted bytes in integration_configs.config_encrypted

# Decryption at read
decrypted = fernet.decrypt(encrypted).decode()
config = json.loads(decrypted)
```

**Security rules:**

1. FERNET_KEY loaded from environment variable only
2. API keys never logged, never in responses
3. Encrypted at rest in PostgreSQL BYTEA column
4. Decrypted only in memory during API calls
5. Key rotation: re-encrypt all configs on key change

### 4.7 Circuit Breaker for Trello

```
Service: trello
Redis key: circuit_breaker:trello
Failure threshold: 3 consecutive failures
Open duration: 5 minutes
Half-open: 1 trial request after cooldown

On OPEN: queue ticket as status="pending_sync"
On recovery: process all pending_sync tickets
```

### 4.8 Error Handling

| Scenario                | Action                                          |
| ----------------------- | ----------------------------------------------- |
| Trello API down (5xx)   | Circuit breaker ? queue as pending_sync         |
| Rate limited (429)      | Exponential backoff (1s, 2s, 4s), max 3 retries |
| Invalid credentials     | Mark integration as inactive, notify user       |
| Card already exists     | Idempotency check prevents duplicate            |
| LLM draft fails         | Use template-based fallback description         |
| Sync finds deleted card | Mark ticket as archived locally                 |

---

## 5. Dependencies

| Dependency             | Purpose                                |
| ---------------------- | -------------------------------------- |
| PostgreSQL             | Tickets, integration configs           |
| Redis                  | Circuit breaker state, Dramatiq broker |
| Dramatiq + APScheduler | Async creation + 15-min sync           |
| Trello API             | Card CRUD + status sync                |
| cryptography (Fernet)  | API key encryption                     |
| Qwen3-4B (Ollama)    | Ticket draft generation (optional)     |
| httpx                  | Async HTTP client for Trello API       |

---

## 6. Testing Strategy

| Test                     | Type        | Description                                |
| ------------------------ | ----------- | ------------------------------------------ |
| Auto-trigger HIGH        | Unit        | HIGH severity ? ticket created             |
| Auto-trigger CRITICAL    | Unit        | CRITICAL severity, 24h due date            |
| No trigger MEDIUM        | Unit        | MEDIUM severity ? no auto-creation         |
| Idempotency              | Unit        | Same article+user ? no duplicate ticket    |
| LLM draft                | Integration | Card description generated (4B)            |
| LLM fallback             | Unit        | LLM timeout ? template description used    |
| Fernet encryption        | Unit        | Config encrypted/decrypted correctly       |
| Trello API mock          | Integration | Card created with correct labels/due       |
| Status sync              | Integration | Trello list change ? local status update   |
| Circuit breaker open     | Unit        | 3 failures ? tickets queued                |
| Circuit breaker recovery | Integration | After cooldown ? pending tickets processed |
| Credential validation    | Unit        | Invalid key ? integration deactivated      |

---

## 7. Acceptance Criteria

- [ ] HIGH severity auto-creates Trello card (72h SLA)
- [ ] CRITICAL severity auto-creates Trello card (24h SLA)
- [ ] Cards include severity label, due date, structured description
- [ ] Idempotent � no duplicate cards per article+user+provider
- [ ] LLM drafts card description with fallback to template
- [ ] Status synced from Trello every 15 minutes
- [ ] API keys encrypted at rest with Fernet
- [ ] Circuit breaker prevents cascade on Trello outages
- [ ] Manual ticket creation available for any severity
- [ ] Ticket statistics (by status/severity) exposed via API

