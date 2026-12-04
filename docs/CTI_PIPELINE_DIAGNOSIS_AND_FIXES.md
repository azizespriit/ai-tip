# CTI Pipeline — Diagnosis Report & Production-Ready Fixes

**Date:** 2026-04-04  
**Test Sources:** Krebs on Security, BleepingComputer, NYTimes Tech  
**Pipeline:** 5-stage (Fetch → Clean → Extract → Enrich → Embed)

---

## 1. Executive Summary

| Metric                       | Value                       |
| ---------------------------- | --------------------------- |
| Articles fetched (RSS)       | 51                          |
| Articles ingested (deduped)  | 26                          |
| Articles embedded (success)  | **16**                      |
| Articles rejected (correct)  | **10**                      |
| IOCs extracted               | 25 (19 CVE, 6 domain)       |
| Threat entities              | 453                         |
| CTI tags                     | 102                         |
| ATT&CK technique mappings    | 64                          |
| CVEs enriched (NVD/EPSS/KEV) | 19                          |
| Qdrant vectors               | 16 × 1024-dim (BAAI/bge-m3) |

**Pipeline is now fully operational end-to-end.** All 16 valid CTI articles flow through all 5 stages. The 10 rejected articles were correctly filtered (8 had only RSS summaries with <100 words, 2 had 0% CTI keyword density).

---

## 2. Bugs Found & Fixed

### Bug #1 — Config Attribute Name Mismatch (Stage 3 — CRITICAL)

**File:** `app/slices/cti/workers/extract_tasks.py`  
**Symptom:** `AttributeError: 'Settings' object has no attribute 'cti_stage3_attack_bert_embedding_batch_size'`  
**Root Cause:** Code used `_bert_` prefix in 5 setting names, but `config.py` defined them without `_bert_`.

| Code referenced (WRONG)                          | Config defines (CORRECT)                    |
| ------------------------------------------------ | ------------------------------------------- |
| `cti_stage3_attack_bert_embedding_batch_size`    | `cti_stage3_attack_embedding_batch_size`    |
| `cti_stage3_attack_bert_top_k_retrieval`         | `cti_stage3_attack_top_k_retrieval`         |
| `cti_stage3_attack_bert_keyword_evidence_window` | `cti_stage3_attack_keyword_evidence_window` |
| `cti_stage3_attack_bert_min_semantic_confidence` | `cti_stage3_attack_min_semantic_confidence` |
| `cti_stage3_attack_bert_min_keyword_confidence`  | `cti_stage3_attack_min_keyword_confidence`  |

**Fix Applied:** Renamed all 5 attribute accesses to match `config.py`.

---

### Bug #2 — Corpus Path Off-by-One (Stage 3 — CRITICAL)

**File:** `app/slices/cti/workers/extract_tasks.py`  
**Symptom:** `FileNotFoundError` when loading `attack_techniques.json`  
**Root Cause:** `Path(__file__).resolve().parents[2]` resolved to `app/` instead of `app/slices/cti/`. File is at `.parents[1] / "data" / "attack_techniques.json"`.

**Fix Applied:** Changed `parents[2]` → `parents[1]`.

---

### Bug #3 — Dramatiq TimeLimitExceeded (ALL Stages — CRITICAL)

**Symptom:** `dramatiq.middleware.time_limit.TimeLimitExceeded` killing Stage 3 workers after 10 minutes.  
**Root Cause:** Dramatiq's default `time_limit` is 600,000ms (10 min). Stage 3 loads 3 ML models (SecureBERT NER, mDeBERTa classifier, AttackBERT) on CPU — first-run model download + inference easily exceeds 10 minutes.

**Fix Applied:** Added explicit `time_limit` to ALL CTI actor decorators:

| File                 | Actor                          | Time Limit               |
| -------------------- | ------------------------------ | ------------------------ |
| `fetch_tasks.py`     | `run_cti_source_fetch`         | 15 min (900,000ms)       |
| `ingestion_tasks.py` | `run_cti_due_sources`          | 15 min (900,000ms)       |
| `clean_tasks.py`     | `stage2_clean_article`         | 15 min (900,000ms)       |
| `extract_tasks.py`   | `stage3_extract_article`       | **30 min** (1,800,000ms) |
| `enrich_tasks.py`    | `stage4_enrich_article`        | 15 min (900,000ms)       |
| `enrich_tasks.py`    | `stage4_refresh_epss_all_cves` | 15 min (900,000ms)       |
| `embed_tasks.py`     | `stage5_embed_article`         | 15 min (900,000ms)       |
| `embed_tasks.py`     | `stage5_reembed_article`       | 15 min (900,000ms)       |

---

## 3. Rejection Analysis

The 10 rejected articles are **correct rejections**:

| Reason                               | Count | Details                                                                |
| ------------------------------------ | ----- | ---------------------------------------------------------------------- |
| RSS summary only (<100 words)        | 8     | Sites blocked full-text extraction; only RSS `<description>` available |
| Non-CTI content (0% keyword density) | 2     | SpaceX IPO article, LinkedIn Chrome extensions article                 |

The cleaner's `usability_decision = "rejected"` logic is working as intended.

---

## 4. Production-Ready Recommendations

### 4.1 — Add Dead-Letter Queue (DLQ) Monitoring & Auto-Recovery

**Problem:** When messages fail and land in Dramatiq's DLQ (`*.DQ` Redis keys), they are silently lost. No alerting, no retry path.

**Solution:**

```python
# app/slices/cti/workers/dlq_monitor.py
import dramatiq
import structlog
from app.core.infrastructure.queue.dramatiq_broker import broker

log = structlog.get_logger(__name__)

@dramatiq.actor(queue_name="heartbeat", max_retries=0, time_limit=300_000)
def monitor_dead_letter_queues() -> None:
    """Scheduled task: check DLQ sizes and alert."""
    redis = broker.client
    dlq_keys = [k.decode() for k in redis.keys("*.DQ")]
    for key in dlq_keys:
        size = redis.llen(key)
        if size > 0:
            queue_name = key.replace(".DQ", "")
            log.warning("dlq_messages_found", queue=queue_name, count=size)
            # TODO: integrate with alerting (Slack, email, PagerDuty)
```

Add to scheduler:

```python
scheduler.add_job(monitor_dead_letter_queues.send, "interval", minutes=5, id="dlq_monitor")
```

### 4.2 — Stuck Article Recovery Cron

**Problem:** Articles can get stuck at intermediate statuses (`cleaned`, `extracted`, `enriched`) if worker messages are lost during restarts.

**Solution:**

```python
# app/slices/cti/workers/recovery_tasks.py
@dramatiq.actor(queue_name="heartbeat", max_retries=0, time_limit=600_000)
def recover_stuck_articles() -> None:
    """Re-dispatch articles stuck at intermediate statuses for > 30 min."""
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from app.core.infrastructure.database import SessionLocal
    from app.slices.cti.models import CtiArticle

    threshold = datetime.now(timezone.utc) - timedelta(minutes=30)

    with SessionLocal() as session:
        # Articles stuck at 'cleaned' → re-dispatch to Stage 3
        stuck_cleaned = session.execute(
            select(CtiArticle).where(
                CtiArticle.status == "cleaned",
                CtiArticle.updated_at < threshold,
            )
        ).scalars().all()

        for article in stuck_cleaned:
            stage3_extract_article.send(article_id=str(article.id), ...)
            log.info("recovered_stuck_article", article_id=str(article.id), from_status="cleaned")

        # Similarly for 'extracted' → Stage 4 and 'enriched' → Stage 5
```

Add to scheduler:

```python
scheduler.add_job(recover_stuck_articles.send, "interval", minutes=10, id="stuck_recovery")
```

### 4.3 — Separate Worker Processes by Queue

**Problem:** A single worker container runs ALL queues (ingestion, processing, enrichment, embedding). Heavy Stage 3 ML tasks (loading 3 models, ~4-6 GB RAM) can starve lightweight stages.

**Solution:** In `docker-compose.yml`, split into specialized workers:

```yaml
backend-worker-ingest:
  <<: *backend-common
  container_name: nids_worker_ingest
  command: ["sh", "-c", "dramatiq app.tasks --processes 1 --threads 4 --queues ingestion heartbeat"]

backend-worker-ml:
  <<: *backend-common
  container_name: nids_worker_ml
  command: ["sh", "-c", "dramatiq app.tasks --processes 1 --threads 2 --queues processing"]
  deploy:
    resources:
      limits:
        memory: 8G

backend-worker-enrich:
  <<: *backend-common
  container_name: nids_worker_enrich
  command: ["sh", "-c", "dramatiq app.tasks --processes 1 --threads 4 --queues enrichment embedding"]
```

### 4.4 — Add `max_retries` with Backoff for Transient Failures

**Problem:** All actors have `max_retries=0`. Any transient failure (network timeout to NVD API, Qdrant unavailable) permanently fails the article.

**Solution:**

```python
@dramatiq.actor(
    queue_name=ENRICHMENT_QUEUE,
    max_retries=3,
    min_backoff=15_000,     # 15s
    max_backoff=300_000,    # 5min
    time_limit=900_000,
)
def stage4_enrich_article(...):
    ...
```

Apply `max_retries=3` to Stages 4 and 5 (network-dependent). Keep `max_retries=0` for Stages 2-3 (local computation — retries won't help if the logic itself fails).

### 4.5 — Classifier Timeout Tuning

**Problem:** The mDeBERTa zero-shot classifier times out at 60 seconds on CPU (~43% of first-run time is HuggingFace model loading). Falls back to a deterministic keyword-based classifier.

**Solution Options:**

1. **Pre-warm models on worker startup** — Load models in `worker_process_setup` middleware before accepting messages.
2. **Increase classifier timeout** to 180s in config (`cti_stage3_classifier_timeout`).
3. **Use GPU** — Add NVIDIA GPU support to `docker-compose.yml` for the ML worker.

### 4.6 — Idempotent Stage Dispatching

**Problem:** Re-dispatching messages during recovery can cause duplicate processing if the original message is still in-flight.

**Solution:** Check article status before processing in each actor:

```python
def stage5_embed_article(*, article_id: str, ...):
    with SessionLocal() as session:
        article = session.get(CtiArticle, article_id)
        if article.status == "embedded":
            log.info("already_embedded", article_id=article_id)
            return  # Idempotent — skip
```

This pattern is already partially implemented (Stage 3 has `skip_reason=already_terminal`). Ensure all stages have it.

### 4.7 — Health Check for ML Model Availability

**Problem:** Worker health check (`app.healthcheck worker`) only checks process liveness, not ML model readiness.

**Solution:** Add model readiness probe:

```python
# app/healthcheck.py — extend worker check
def check_worker_health():
    # Existing: check Dramatiq process
    # New: check model cache exists
    model_paths = [
        "~/.cache/huggingface/hub/models--BAAI--bge-m3",
        "~/.cache/huggingface/hub/models--dslim--SecureBERT2.0-NER",
    ]
    for path in model_paths:
        if not Path(path).expanduser().exists():
            return {"status": "warming", "missing_model": path}
    return {"status": "ready"}
```

---

## 5. Files Modified During This Session

| File                                        | Change                                                   |
| ------------------------------------------- | -------------------------------------------------------- |
| `app/slices/cti/workers/extract_tasks.py`   | Fixed 5 config attr names, corpus path, added time_limit |
| `app/slices/cti/workers/clean_tasks.py`     | Added `time_limit=900_000`                               |
| `app/slices/cti/workers/enrich_tasks.py`    | Added `time_limit=900_000` (2 actors)                    |
| `app/slices/cti/workers/embed_tasks.py`     | Added `time_limit=900_000` (2 actors)                    |
| `app/slices/cti/workers/fetch_tasks.py`     | Added `time_limit=900_000`                               |
| `app/slices/cti/workers/ingestion_tasks.py` | Added `time_limit=900_000`                               |

---

## 6. Pipeline Flow — Verified End-to-End

```
RSS Feed (51 items)
  │
  ▼
Stage 1: Fetch → 26 unique articles (25 duplicates filtered by content_hash/canonical_url)
  │
  ▼
Stage 2: Clean → 16 usable (8 RSS-summary-only rejected, 2 non-CTI rejected)
  │
  ▼
Stage 3: Extract (SecureBERT NER + mDeBERTa classifier + AttackBERT + IOC regex)
  │         → 453 entities, 102 tags, 64 ATT&CK mappings, 25 IOCs
  │
  ▼
Stage 4: Enrich (NVD API + EPSS + KEV lookups)
  │         → 19 CVEs enriched with CVSS scores, EPSS percentiles, KEV status
  │
  ▼
Stage 5: Embed (BAAI/bge-m3 → Qdrant)
            → 16 vectors (1024-dim) in Qdrant collection "cti_articles"
```

All 16 articles: **✅ embedded** | All 10 non-CTI: **✅ correctly rejected**
