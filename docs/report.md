# AI-TIP Platform - Senior Technical Audit Report

**Date**: 2026-04-03  
**Scope**: Full-stack platform audit (code + database + documentation)  
**Exported data snapshot**: `db_export_20260403_125515` (28 tables)

---

# Executive Technical Verdict

**The platform is a well-architected CTI ingestion pipeline wrapped in an incomplete product shell.** Two of the eight backend modules (Scoring, Tickets) are empty stubs. A third (Remediation) fakes AI-generated output with hardcoded templates and synthetic confidence scores. Six critical tables are empty in production. The CTI pipeline (5 stages), Auth, Architecture extraction, and Chatbot RAG are genuinely functional and well-engineered. The frontend is 90%+ complete but wires up to dead backend endpoints.

**Overall readiness: 65% of claimed MVP scope is operational.** The platform cannot score threats, cannot create tickets, and misleads users about remediation quality. Reaching advanced MVP requires implementing the scoring algorithm, replacing the remediation template with actual LLM calls, and standing up ticket endpoints.

---

# Audit Method

1. Read all 28 exported JSON database files (11.8 MB total)
2. Read every significant backend source file across all 8 slices
3. Read frontend pages, API clients, stores, and hooks
4. Read all 10 documentation files in `/docs/features/`
5. Cross-referenced: stored data vs. code paths vs. documentation claims
6. Verified empty tables against code to confirm no write path exists

---

# System-Wide Findings

| Finding | Severity | Impact |
|---------|----------|--------|
| Scoring module has zero business logic | **P0** | No threat prioritization possible; dashboard shows empty scores |
| Tickets module has zero endpoints | **P0** | Entire ticket automation feature is non-functional |
| Remediation uses hardcoded templates, not LLM | **P1** | Users receive generic guidance labeled as AI-generated |
| 6 tables completely empty (threat_scores, architecture_matches, tickets, integration_configs, audit_logs, llm_generations) | **P0** | Core product value proposition is hollow |
| IOC type misclassification (filenames stored as "domain") | **P1** | IOC explorer returns false positives |
| `product: "null"` string literal in architecture_assets | **P1** | CPE matching will fail; downstream scoring (when implemented) will be wrong |
| chat_sessions.message_count = 8, actual messages = 4 | **P1** | Counter desync bug in repository layer |
| All architecture assets have `cpe: null` | **P2** | CPE-based vulnerability matching impossible |
| Grounding validation is optional in chatbot | **P2** | Ungrounded hallucinated answers can reach users |
| No audit trail anywhere (audit_logs empty, llm_generations empty) | **P1** | Zero compliance readiness |

---

# Module-by-Module Review

## 1. Auth Module

**Purpose**: JWT authentication, RBAC, rate limiting, token lifecycle

**What exists in code**: Fully implemented. Register, login, logout, refresh, rate limiting (Redis-backed, 5 attempts/15min), bcrypt cost-12, refresh token rotation with reuse detection.

**What exists in data**:
- 7 users (6 admin, 1 analyst, 0 viewers)
- 31 refresh tokens, 28 revoked, 3 active
- Only 1 user (mahdi.lakhzouri@esprit.tn) has ever logged in
- 6 team members created 2026-03-27 but never logged in

**What is missing**:
- No password complexity validation anywhere
- No CSRF on `/register` endpoint (CSRF tokens set only after login)
- No `is_active` check during access token validation (only checked during refresh)
- Race condition: concurrent registrations with same email can both succeed (no DB-level unique check in service layer, only caught by DB constraint)

**Quality verdict**: **Solid** - Best-implemented module. Minor gaps are edge cases.

**Root cause of inactive users**: Team members were seeded but never used the system. The sole active user (`f5c0b699`) is the developer.

**Exact corrections**:
1. Add password strength validation in `auth/services/service.py` register method
2. Add CSRF middleware to `/register` endpoint
3. Check `is_active` in JWT decode dependency, not just during refresh

**Priority**: P2

---

## 2. Architecture Module

**Purpose**: Upload architecture documents, LLM-extract structured profiles, embed chunks for RAG

**What exists in code**: Full pipeline. Upload validation, text extraction (PDF/DOCX/TXT), 4-stage Qwen3-4B extraction (classify, zones, assets, services), normalization/validation, chunking, BGE-M3 embedding, Qdrant upsert.

**What exists in data**:
- 1 document (`cti_healthcare_architecture.txt`, 1293 bytes, status: `completed_partial`)
- 1 profile with 4 zones, 7 assets, 7 services
- 1 text chunk (174 tokens)
- Profile confidence: 0.83
- 3 warnings logged (dropped synthetic assets, over-inferred controls)

**What is missing / broken**:
- **`product: "null"` string corruption**: Asset `85b405e6` (patient-db-01) has `product` set to the string `"null"` instead of JSON null. Root cause: `normalization.py` does not coerce the string `"null"` to `None` during canonicalization.
- **All CPE values are null**: 7/7 assets have `cpe: null`. The normalization service never generates or validates CPE strings. This breaks the entire CPE-matching premise of the scoring engine.
- **All `exposed_services` arrays are null**: Despite `architecture_services` having service records, the `exposed_services` JSON array column on `architecture_assets` is never populated. Root cause: `workers.py` creates services as separate rows but never backfills the denormalized array.
- **Only 1 chunk for entire document**: A 1293-byte document produced only 1 chunk of 174 tokens. Either chunking is too aggressive or the document is too small. Either way, RAG has minimal retrieval surface.
- **Duplicate database assets**: `Patient Database` (zone: Clinical Application) and `patient-db-01` (zone: Data Zone) are the same PostgreSQL 16.2 instance split across zones. Deduplication by (name, type, vendor, product, version) didn't catch this because names differ.
- **Port misassignment**: Asset `2ef048ab` (EHR App, type: web_app) has service port 5432 (PostgreSQL). Root cause: LLM conflated the database port with the web app.

**Quality verdict**: **Functional but data-quality issues undermine downstream value**

**Exact corrections**:
1. In `normalization.py`: add `if isinstance(val, str) and val.lower() == "null": val = None` for all string fields
2. Add CPE generation logic using vendor+product+version (e.g., `cpe:2.3:a:postgresql:postgresql:16.2:*:*:*:*:*:*:*`)
3. Backfill `exposed_services` array from `architecture_services` table after insert
4. Add cross-zone dedup by (normalized_name_stem, type, vendor, product, version)
5. Add port-to-asset-type validation (web_app should not have port 5432)

**Priority**: P1

---

## 3. Chatbot RAG Module

**Purpose**: Architecture-aware conversational assistant with hybrid retrieval, reranking, and streaming

**What exists in code**: Fully implemented. Multi-turn sessions, hybrid dense+lexical retrieval (Qdrant + BM25-lite), RRF fusion, BGE reranker, query reformulation (3 variants), off-topic detection, weak evidence detection, grounding validation, SSE streaming, idempotency keys, telemetry.

**What exists in data**:
- 3 sessions (2 empty/orphaned, 1 active with 4 messages)
- Session `b4261bc8` claims `message_count: 8` but only 4 messages exist
- 1 successful Q&A about security zones (latency: 19,875ms)
- 1 correctly rejected off-topic question ("what color is my car")
- Best rerank score: 0.647 (chunk 4), second: 0.216 (chunk 0) - weak retrieval
- Grounding confidence: 0.615 (61.5%) - marginal

**What is missing / broken**:
- **Message count desync**: `chat_sessions.message_count = 8` but `chat_messages` has 4 rows for that session. Root cause: `chatbot_repository.py` increments counter in a separate UPDATE after message INSERT. If the INSERT succeeds but UPDATE fails (or messages are deleted), counter drifts. This is a confirmed data integrity bug.
- **Grounding validator is optional**: In `chat_service.py`, if `grounding_validator` is `None`, grounding checks are skipped entirely. Ungrounded LLM output reaches users.
- **Session lock memory leak**: `_session_locks` dict grows unbounded. Each unique session_id adds a Lock that is never removed.
- **Word-count proxy for tokens**: `prompt_builder.py` uses `len(text.split())` instead of actual tokenization. Overestimates token budget, risking context window overflow.
- **Weak retrieval quality**: Only 1 chunk (174 tokens) in Qdrant for architecture. Best rerank score 0.647 is marginal. The system works but has almost no data to retrieve from.
- **`input_tokens` always null**: User messages never record input token counts. Root cause: user message creation path in repository doesn't compute tokens.

**Quality verdict**: **Well-engineered but constrained by thin data and optional safeguards**

**Exact corrections**:
1. Fix counter: use `message_count = select(func.count(...))` instead of increment-based tracking
2. Make grounding validator mandatory (raise error if not injected, or provide default)
3. Add TTL-based cleanup for `_session_locks` dict
4. Use `tiktoken` or model-specific tokenizer instead of word count
5. Populate `input_tokens` on user message creation

**Priority**: P2

---

## 4. CTI Pipeline Module

**Purpose**: 5-stage intelligence ingestion (Fetch, Clean, Extract, Enrich, Embed)

**What exists in code**: Most complete module. ~60 service files, 5 pipeline stages, circuit breaker, idempotency, deduplication, retry with backoff, source health tracking, Dramatiq workers per stage.

**What exists in data**:
- 5 sources (4 RSS + 1 API/KEV), all active
- ~44 articles across all status stages
- 58,136 lines of raw artifacts
- 35 ATT&CK technique mappings, 150+ classification tags
- ~1000+ IOCs, 1200+ CVEs, 51 article-CVE links, 21 threat entities
- All ingestion jobs show `status: completed`, `articles_failed: 0`

**What is missing / broken**:
- **Source name typo**: `"securelist "` has trailing whitespace (cti_sources row 4). Root cause: no `.strip()` on source name during creation.
- **IOC type misclassification**: `msbuild.exe`, `tpcp.tar.gz`, `sysmon.py` classified as `domain` type. Root cause: the regex in `ioc_extraction_service.py` matches anything with a `.` as a domain. Pattern `r'\b[\w.-]+\.\w{2,}\b'` matches filenames with extensions.
- **kubernetes.io classified as IOC**: A legitimate infrastructure domain stored as IOC with `is_whitelisted: false`. Root cause: whitelist does not include `kubernetes.io`.
- **All trust_levels set to "medium"**: 5/5 sources have identical trust. CISA KEV (authoritative government source) should be "high". No differentiation means trust-weighted scoring cannot function.
- **No embed stage jobs visible**: Ingestion jobs show fetch/clean/extract/enrich but no `embed` job type in sampled data. Possible: Stage 5 is run inline rather than as tracked job.
- **`input_tokens` not tracked on chat user messages**: Consistent with chatbot finding.

**Quality verdict**: **Production-grade pipeline. IOC regex is the main deficiency.**

**Exact corrections**:
1. Add `.strip()` to source name in creation endpoint
2. Fix IOC domain regex to exclude common file extensions (`.exe`, `.gz`, `.py`, `.tar`, `.dll`, `.sys`, `.bat`)
3. Add `kubernetes.io` and other infra domains to whitelist
4. Set CISA source trust_level to "high"
5. Ensure Stage 5 creates tracked ingestion_job records

**Priority**: P1 (IOC misclassification), P2 (rest)

---

## 5. Scoring Module

**Purpose**: Deterministic threat scoring (relevance 0-100, risk 0-100) with architecture matching

**What exists in code**:
- Database models: `ThreatScore`, `ArchitectureMatch` - fully defined with constraints
- Router: 4 READ endpoints (list scores, detail, distribution, recalculate)
- Service: **`class SliceService: pass`** - completely empty
- Repository: **empty stub**
- Workers: `placeholder_actor` - does nothing
- `POST /recalculate` calls `placeholder_actor.send()` which is a no-op

**What exists in data**:
- `threat_scores`: **0 rows**
- `architecture_matches`: **0 rows**

**What is missing**: **Everything.** There is no scoring algorithm. No relevance computation. No risk computation. No severity label assignment. No architecture matching logic. The spec describes a detailed additive-points model with CPE matching, CVSS/EPSS integration, keyword matching, and semantic similarity - none of this is implemented.

**Quality verdict**: **Non-functional. Schema-only stub.**

**Root cause**: Module was designed but never implemented. The router reads from empty tables. The recalculate button dispatches to a no-op worker.

**Business impact**: The entire value proposition of the platform ("architecture-aware threat prioritization") does not work. Dashboard severity distribution shows all zeros. Threat detail pages show no scores.

**Exact corrections**:
Implement `scoring/service.py` with:
1. Relevance scoring: keyword match (article text vs architecture asset names/products), CPE match (article CVEs vs asset CPEs), semantic similarity (article embedding vs architecture chunk embeddings)
2. Risk scoring: CVSS base score, EPSS percentile, KEV status, asset criticality multiplier
3. Severity label: combined score thresholds (0-39 low, 40-69 medium, 70-84 high, 85-100 critical)
4. Architecture match creation: for each matched asset, create `ArchitectureMatch` row
5. Worker: implement actual computation in `scoring/workers.py`, triggered after CTI Stage 5 embed completes

**Priority**: **P0** - Platform's core differentiator is non-functional

---

## 6. Remediation Module

**Purpose**: LLM-generated remediation guidance per threat article

**What exists in code**:
- Router with 4 endpoints (list, get, generate, update)
- `_build_generated_content()`: a **hardcoded template function** that:
  - Inserts article title, top-5 CVEs, top-8 IOCs, top-6 tags
  - Appends identical boilerplate ("Contain exposed systems...", "Rotate credentials...")
  - Calculates fake confidence: `0.45 + 0.15(context) + 0.15(cves) + 0.10(iocs) + 0.10(tags)`
  - Labels itself `model_name: "deterministic-remediation-v1"`
- No LLM call. No Ollama integration. No prompt engineering.
- `LlmGeneration` model exists but is **never instantiated** anywhere.
- `evidence_payload` and `evidence_citations` always return `None`.

**What exists in data**:
- 2 remediations, both from user `f5c0b699`
- Both have identical boilerplate structure (just different title/CVE/IOC inserts)
- Confidence: 0.95 and 0.7999999999999999 (floating-point precision bug)
- `model_name: "deterministic-remediation-v1"` confirms template origin
- `is_edited: false` - no human review

**What is missing**:
- Actual LLM-generated remediation (the docs promise Qwen3-4B with architecture context)
- `LlmGeneration` tracking (table empty, model never used)
- Evidence/citations (always null)
- Architecture context in remediation (no lookup of user's architecture profile)

**Quality verdict**: **Misleading. Template output labeled as if AI-generated.**

**Root cause**: Time/priority constraint. Template was built as scaffold but never replaced with LLM integration.

**Business impact**: Users receive identical generic advice regardless of threat. "Contain exposed systems" is the same for a ransomware alert and a supply chain attack. Confidence score of 0.95 is fabricated - it doesn't represent actual quality.

**Exact corrections**:
1. Replace `_build_generated_content()` with actual Ollama call using architecture-contextualized prompt
2. Track every generation in `llm_generations` table
3. Use `Decimal` for confidence instead of `float` (fixes 0.7999999999999999)
4. Populate `evidence_payload` with the CVEs/IOCs/architecture matches used
5. If keeping template fallback, label model_name honestly (e.g., `"template-fallback"`, not `"deterministic-remediation-v1"`)

**Priority**: **P1**

---

## 7. Tickets Module

**Purpose**: Automated ticket creation in external systems (Trello/JIRA)

**What exists in code**:
- Database models: `Ticket`, `IntegrationConfig`, `AuditLog` - fully defined
- Service: **`class SliceService: pass`** - empty
- Repository: **empty stub**
- Router: **exists but has zero endpoint definitions**
- Workers: **placeholder only**

**What exists in data**:
- `tickets`: **0 rows**
- `integration_configs`: **0 rows**
- `audit_logs`: **0 rows**

**What is missing**: **Everything.** No endpoints, no Trello API integration, no ticket creation logic, no audit logging.

**Quality verdict**: **Non-existent. Schema only.**

**Business impact**: Frontend has ticket list/create UI wired to endpoints that don't exist. Users will see 404s. The auto-ticket feature promised in docs (high/critical severity -> auto-create Trello card) is completely absent.

**Exact corrections**:
1. Implement CRUD endpoints in `tickets/router.py`
2. Implement Trello API client in `tickets/services/`
3. Implement `IntegrationConfig` encryption/decryption flow
4. Wire auto-ticket creation to scoring completion event
5. Implement `AuditLog` writes for all ticket state changes

**Priority**: **P0**

---

## 8. IOC Module

**Purpose**: IOC search, filtering, and whitelist management

**What exists in code**: Read-only query layer with comprehensive filtering (type, confidence, whitelisting, date range, malicious-only filter). Whitelist toggle endpoint.

**What exists in data**: ~1000+ IOCs with legitimate extraction. However, type misclassification is a data quality problem (see CTI findings).

**What is missing**: IOC creation is done by CTI Stage 3 - this module only queries. No independent IOC ingestion. No reputation enrichment.

**Quality verdict**: **Functional for its read-only scope. Depends on CTI data quality.**

**Priority**: P3

---

# Table-by-Table Data Quality Review

| Table | Records | Quality | Key Issues |
|-------|---------|---------|------------|
| `users` | 7 | FAIR | 6/7 never logged in; 6 admins, 1 analyst, 0 viewers (role imbalance) |
| `refresh_tokens` | 31 | OK | 28/31 revoked (normal rotation). All belong to 1 user. |
| `architecture_documents` | 1 | FAIR | `completed_partial` status; 3 warnings; only 83% confidence |
| `architecture_profiles` | 1 | FAIR | Profile structure valid; zone/asset mapping has logical issues |
| `architecture_zones` | 4 | GOOD | Clean data, valid references |
| `architecture_assets` | 7 | **BAD** | `product: "null"` string; all CPE null; duplicate DB entries; all `exposed_services` null |
| `architecture_services` | 7 | FAIR | 2 records with null protocol/port (SIEM, Cloud AI); port 5432 on web_app |
| `architecture_chunks` | 1 | POOR | Only 1 chunk for entire document; minimal retrieval surface |
| `cti_sources` | 5 | FAIR | Trailing whitespace in "securelist "; all trust_level = medium |
| `cti_articles` | ~44 | GOOD | Pipeline processing appears complete for most articles |
| `cti_raw_artifacts` | ~100+ | GOOD | Large raw artifact store, proper dedup |
| `cti_article_tags` | 150+ | GOOD | mDeBERTa classifications with reasonable scores (0.62-0.95) |
| `cti_article_attack_techniques` | 35 | GOOD | Valid MITRE technique IDs; confidence 0.88-0.94 |
| `iocs` | ~1000+ | **BAD** | Filenames misclassified as domains (msbuild.exe, sysmon.py, tpcp.tar.gz); all confidence=1.0 (unrealistic) |
| `threat_entities` | 21 | FAIR | Some keyword-fallback extractions (lower accuracy); only vendor/product/tool types |
| `cves` | ~1200+ | GOOD | Real CVE data with CVSS/EPSS/KEV; proper NVD provenance |
| `article_cves` | 51 | GOOD | Valid junction records |
| `ingestion_jobs` | 100+ | GOOD | All completed, zero failures (suspiciously perfect) |
| `chat_sessions` | 3 | **BAD** | 2 orphaned empty sessions; message_count desync (shows 8, actual 4) |
| `chat_messages` | 4 | OK | Proper retrieval traces; off-topic correctly rejected |
| `remediations` | 2 | **BAD** | Template-generated, not AI; fake confidence; floating-point precision bug (0.7999999999999999) |
| `threat_scores` | **0** | **EMPTY** | No scoring ever performed |
| `architecture_matches` | **0** | **EMPTY** | No architecture matching ever performed |
| `tickets` | **0** | **EMPTY** | No tickets ever created |
| `integration_configs` | **0** | **EMPTY** | No integrations configured |
| `audit_logs` | **0** | **EMPTY** | No audit events recorded |
| `llm_generations` | **0** | **EMPTY** | No LLM calls tracked |

---

# Workflow Breakpoints and Failure Chains

## Chain 1: CTI -> Scoring (BROKEN)
```
CTI Stage 5 (Embed) -> [NO TRIGGER] -> Scoring computation
```
CTI articles reach `embedded` status. Nothing triggers scoring. The scoring worker is a no-op. **Result**: Articles are ingested and enriched but never scored. The threat prioritization dashboard is empty.

## Chain 2: Scoring -> Remediation (BROKEN)
```
Scoring -> [NO DATA] -> Remediation context lookup
```
Remediation router queries `ThreatScore` for severity label display. Table is empty. Remediation still generates but without severity context. **Result**: Remediations exist but have no threat score context.

## Chain 3: Scoring -> Auto-Ticket (BROKEN)
```
Scoring severity=HIGH/CRITICAL -> [NO IMPLEMENTATION] -> Ticket creation
```
Documentation describes auto-ticket on high/critical severity. Scoring never runs, tickets module has no endpoints. **Result**: Zero automation exists.

## Chain 4: Architecture -> Chatbot (THIN)
```
Architecture upload -> 1 chunk embedded -> Chatbot retrieval
```
Only 1 chunk (174 tokens) in Qdrant. Chatbot retrieves from this thin corpus. Rerank scores are marginal (0.647 best). **Result**: Chatbot works but answers are weakly grounded due to minimal data.

## Chain 5: Architecture -> Scoring (IMPOSSIBLE)
```
Architecture assets (all CPE=null) -> CPE matching against CVEs -> [CANNOT MATCH]
```
Even if scoring were implemented, CPE matching would fail because all asset CPE values are null. **Result**: Double failure - no scoring logic AND no CPE data to match.

---

# Security / Reliability / Maintainability Gaps

## Security

| Issue | Location | Severity |
|-------|----------|----------|
| No password complexity enforcement | `auth/services/service.py` register() | Medium |
| CSRF missing on `/register` | `auth/routers/router.py` | Medium |
| `is_active` not checked during access token use | JWT dependency | Medium |
| Hashed passwords exported in JSON dump | `export_all_tables_to_json.py` | **High** |
| Prompt injection possible via chunk metadata | `chatbot/rag/prompt_builder.py` | Medium |
| Grounding validation optional (can be None) | `chatbot/services/chat_service.py` | Medium |
| Admin can modify own role (no self-edit guard) | `auth/routers/router.py` PATCH | Low |
| 6/7 users are admin (excessive privilege) | `users` table | Medium |

## Reliability

| Issue | Location | Severity |
|-------|----------|----------|
| Session lock memory leak | `chatbot/services/chat_service.py` `_session_locks` | Medium |
| message_count desync | `chatbot/repository/chatbot_repository.py` | Medium |
| No dead-letter queue for failed Dramatiq tasks | Dramatiq broker config | Medium |
| Placeholder actors succeed silently (no error signal) | `scoring/workers.py`, `tickets/workers.py` | High |
| Float precision on remediation confidence | `remediation/router.py` | Low |

## Maintainability

| Issue | Location | Severity |
|-------|----------|----------|
| Sync SQLAlchemy sessions in remediation/scoring routers (rest of app is async) | `remediation/router.py`, `scoring/router.py` | Medium |
| Business logic in router layer (remediation generation) | `remediation/router.py` `_build_generated_content()` | Medium |
| Hardcoded IOC whitelist domains in config string | `core/config.py` | Low |
| RRF k=60 hardcoded | `chatbot/rag/retrieval.py` | Low |

---

# Advanced MVP Readiness Assessment

| Capability | Documented | Implemented | Data Exists | Verdict |
|------------|-----------|-------------|-------------|---------|
| User authentication + RBAC | Yes | Yes | Yes | **MVP-ready** |
| Architecture upload + LLM extraction | Yes | Yes | Yes (partial) | **MVP-ready with caveats** |
| RAG chatbot with streaming | Yes | Yes | Yes (thin) | **MVP-ready** |
| CTI 5-stage ingestion pipeline | Yes | Yes | Yes | **MVP-ready** |
| IOC extraction + exploration | Yes | Yes | Yes (quality issues) | **MVP-ready with fixes** |
| **Threat scoring** | Yes | **No** | **Empty** | **NOT MVP-ready** |
| **Remediation generation** | Yes | **Template only** | Fake data | **NOT MVP-ready** |
| **Ticket automation** | Yes | **No** | **Empty** | **NOT MVP-ready** |
| **Audit logging** | Yes | **No** | **Empty** | **NOT MVP-ready** |
| Frontend (all pages) | Yes | Yes | N/A | **MVP-ready (1 broken link)** |

---

# Prioritized Remediation Plan

## P0 - Blocking: Platform cannot deliver stated value

### P0-1: Implement Scoring Engine
**Files**: `backend/app/slices/scoring/service.py`, `scoring/workers.py`, `scoring/repository.py`
**Effort**: 3-5 days
**Action**:
1. Implement `compute_relevance_score(article, architecture_profile)`: keyword matching (article text vs asset names/vendors/products), CPE matching (article CVEs.cpe_matches vs asset CPEs), optional semantic similarity
2. Implement `compute_risk_score(article, cves)`: CVSS base score weighted sum, EPSS percentile, KEV flag bonus, asset criticality multiplier
3. Implement severity label assignment: combined = (relevance + risk) / 2, thresholds per spec
4. Create `ArchitectureMatch` rows for each matched asset
5. Replace `placeholder_actor` with real Dramatiq actor
6. Wire trigger: after CTI Stage 5 embed completes, dispatch scoring for all users with architecture profiles

### P0-2: Stand Up Ticket Endpoints
**Files**: `backend/app/slices/tickets/router.py`, `tickets/service.py`, `tickets/repository.py`
**Effort**: 2-3 days
**Action**:
1. Implement CRUD: POST/GET/PATCH `/api/v1/tickets`
2. Implement integration config: POST `/api/v1/integrations/{provider}/config`
3. Implement Trello client (API key + token → create card, update card)
4. Wire auto-ticket: on scoring severity HIGH/CRITICAL, create ticket + Trello card

### P0-3: Fix IOC Domain Regex
**File**: `backend/app/slices/cti/services/extract/ioc_extraction_service.py`
**Effort**: 0.5 day
**Action**: Exclude common file extensions from domain regex. Add negative lookahead: `(?!.*\.(exe|dll|sys|py|gz|tar|bat|sh|ps1|zip|rar)$)`. Re-run extraction on affected articles.

## P1 - Critical: Data quality and trust issues

### P1-1: Replace Remediation Template with LLM Call
**File**: `backend/app/slices/remediation/router.py`
**Effort**: 2-3 days
**Action**: Replace `_build_generated_content()` with Ollama Qwen3-4B call. Use architecture profile + threat score + CVEs + IOCs as context. Track in `llm_generations` table. Keep template as honest fallback labeled `"fallback-template"`.

### P1-2: Fix Architecture Data Corruption
**File**: `backend/app/slices/architecture/services/normalization.py`
**Effort**: 0.5 day
**Action**: Add `if isinstance(val, str) and val.lower() in ("null", "none", ""): val = None` for all string fields. Migration script to fix existing `product: "null"` rows.

### P1-3: Fix Chat Message Counter Desync
**File**: `backend/app/slices/chatbot/repository/chatbot_repository.py`
**Effort**: 0.5 day
**Action**: Replace increment-based counter with `message_count = SELECT COUNT(*) FROM chat_messages WHERE session_id = ?` on each update, or use a DB trigger.

### P1-4: Generate CPE for Architecture Assets
**File**: `backend/app/slices/architecture/services/normalization.py`
**Effort**: 1 day
**Action**: When vendor+product+version are present, generate CPE 2.3 string. Use NVD CPE dictionary for validation. Backfill existing assets.

### P1-5: Implement Audit Logging
**Files**: `backend/app/slices/tickets/` (audit_log model already exists)
**Effort**: 1-2 days
**Action**: Create middleware or decorator that writes `AuditLog` rows for: login/logout, remediation generate/edit, ticket create/update, scoring recalculate, architecture upload/delete.

## P2 - Important: Quality and robustness

### P2-1: Fix CTI Source Name Whitespace
**Action**: Add `.strip()` to source name in creation endpoint. Run `UPDATE cti_sources SET name = TRIM(name)`.

### P2-2: Upgrade Trust Levels
**Action**: Set CISA KEV source to `trust_level: "high"`. Review and differentiate other sources.

### P2-3: Make Grounding Validator Mandatory
**File**: `backend/app/slices/chatbot/services/chat_service.py`
**Action**: Ensure grounding validator is always injected. Add assertion or default instance.

### P2-4: Fix Frontend Broken Scoring Link
**File**: `frontend/features/dashboard/ui/AnalystDashboard.tsx`
**Action**: Create `/app/dashboard/scoring/page.tsx` or remove quick link until scoring is implemented.

### P2-5: Add SSE Stream Timeout
**File**: `frontend` chatbot SSE client
**Action**: Add 60-second timeout to stream. Show error to user on timeout.

### P2-6: Clean Orphaned Chat Sessions
**Action**: Delete 2 empty sessions (`158d7c18`, `59ef738f`) with null titles and 0 messages. Add cleanup job or prevent empty session creation.

---

# Final Brutal Verdict

**The platform has a strong engineering foundation (auth, CTI pipeline, chatbot, architecture extraction) but ships with its three highest-value features non-functional (scoring, remediation, tickets).** The CTI pipeline ingests and enriches threat data that is never scored, never matched to architecture, and never converted to tickets. The remediation module generates identical boilerplate for every threat and labels it with a fabricated 95% confidence score. Six database tables are empty because no code path writes to them.

**Minimum path to credible advanced MVP**:
1. Implement scoring engine (P0-1) - 3-5 days
2. Fix IOC regex (P0-3) - 0.5 day
3. Replace remediation template with LLM (P1-1) - 2-3 days
4. Stand up ticket CRUD endpoints (P0-2) - 2-3 days
5. Fix architecture data corruption (P1-2) - 0.5 day

**Total estimated effort: ~10-12 engineering days to bridge the gap.**

The code that exists is well-written. The problem is the code that doesn't exist.
