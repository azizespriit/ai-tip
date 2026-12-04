# AI Platform Stabilization & VRAM Optimization Plan

## Context

The platform runs on a single RTX 3070 Ti Laptop (8GB VRAM) with three GPU-consuming processes: FastAPI web, Dramatiq worker(s), and Ollama daemon. Current VRAM demand is ~17GB due to FP32 models, duplicate bge-m3 instances, 2 worker processes each loading all models, and eager startup warmup. This plan reduces VRAM to ~6.25GB, enforces business gating, and fixes all confirmed anti-patterns.

---

## 1. VRAM Budget: Current vs Target

### Current (~17.2GB — OVERFLOWS 8GB)
| Component | Process | Precision | VRAM |
|-----------|---------|-----------|------|
| bge-m3 (query embed) | Web | FP32 | ~2.2GB |
| bge-reranker-v2-m3 | Web | FP32 | ~1.1GB |
| bge-m3 (arch embed) | Worker 1 | FP32 | ~2.2GB |
| bge-m3 (CTI embed) — **DUPLICATE** | Worker 1 | FP32 | ~2.2GB |
| SecureBERT NER | Worker 1 | FP32 | ~0.44GB |
| mDeBERTa classifier | Worker 1 | FP32 | ~0.34GB |
| AttackBERT/SecBERT | Worker 1 | FP32 | ~0.44GB |
| **All above duplicated** | Worker 2 | FP32 | ~5.64GB |
| Ollama qwen3:4b + KV(32k) | Daemon | Q4 | ~4.1GB |
| **TOTAL** | | | **~17.2GB+** |

### Target (~6.25GB — fits with 1.75GB headroom)
| Component | Process | Device | Precision | VRAM |
|-----------|---------|--------|-----------|------|
| bge-m3 (query embed) | Web | GPU | FP16 | ~1.1GB |
| bge-reranker-v2-m3 | Web | GPU | FP16 | ~0.55GB |
| bge-m3 (**shared** singleton) | Worker | GPU | FP16 | ~1.1GB |
| SecureBERT NER | Worker | **CPU** | FP32 | 0 |
| mDeBERTa classifier | Worker | **CPU** | FP32 | 0 |
| AttackBERT/SecBERT | Worker | **CPU** | FP32 | 0 |
| Ollama qwen3:4b + KV(**4k**) | Daemon | GPU | Q4 | ~3.0GB |
| PyTorch CUDA overhead | — | — | — | ~0.5GB |
| **TOTAL GPU** | | | | **~6.25GB** |

---

## 2. Process Architecture (Final)

```
┌─────────────────────────────────────────────────────────┐
│  Web Process (FastAPI/Uvicorn)                          │
│  GPU models: bge-m3 FP16, bge-reranker FP16            │
│  Lazy-loaded on first chatbot request                   │
│  Chatbot gated by ArchitectureAccessGuard               │
├─────────────────────────────────────────────────────────┤
│  Worker Process (Dramatiq × 1 process, 8 threads)       │
│  GPU model: bge-m3 FP16 (shared singleton)              │
│  CPU models: SecureBERT, mDeBERTa, AttackBERT (FP32)   │
│  All lazy-loaded on first task that needs them           │
├─────────────────────────────────────────────────────────┤
│  Ollama Daemon                                          │
│  qwen3:4b-instruct Q4_K_M, num_ctx=4096                │
│  Managed by Ollama, keep_alive default                  │
├─────────────────────────────────────────────────────────┤
│  Scheduler (APScheduler) — No models, no GPU            │
└─────────────────────────────────────────────────────────┘
```

---

## 3. Changes by Category

### 3A. bge-m3 Deduplication in Worker Process

**Problem**: `_EMBEDDER` (architecture/services/embedding_service.py:15) and `EmbeddingClient._model` (cti/clients/embedding_client.py:16) are separate instances of the same model in the same worker process.

**Fix**: Create a shared embedder module. Both callers import from it.

**New file**: `backend/app/core/embedding/shared_embedder.py`
```python
"""Process-level shared SentenceTransformer singleton for bge-m3."""
from __future__ import annotations
from threading import Lock
import torch
from sentence_transformers import SentenceTransformer
from app.core.config import settings
from app.core.device import load_with_fallback, release_torch_memory, resolve_device

_EMBEDDER: SentenceTransformer | None = None
_LOCK = Lock()

def get_shared_embedder() -> SentenceTransformer:
    global _EMBEDDER
    if _EMBEDDER is not None:
        return _EMBEDDER
    with _LOCK:
        if _EMBEDDER is not None:
            return _EMBEDDER
        model_name = settings.llm_embedding_model
        device_str = resolve_device("auto")
        dtype = torch.float16 if device_str == "cuda" else torch.float32
        def _load(dev: str) -> SentenceTransformer:
            d = torch.float16 if dev == "cuda" else torch.float32
            return SentenceTransformer(model_name, device=dev, model_kwargs={"torch_dtype": d})
        _EMBEDDER = load_with_fallback(_load, device_str, model_name=model_name)
        return _EMBEDDER

def release_shared_embedder() -> None:
    global _EMBEDDER
    with _LOCK:
        _EMBEDDER = None
    release_torch_memory()
```

**Modify**: `backend/app/slices/architecture/services/embedding_service.py`
- Remove `_EMBEDDER` global and `get_embedder()` function (lines 15, 76-88)
- Remove `_warmup_embedder()` (lines 18-23)
- Remove `_release_embedder_after_inference()` (lines 91-94)
- Import `get_shared_embedder, release_shared_embedder` from `app.core.embedding.shared_embedder`
- In `embed_and_upsert()` (line 28): replace `get_embedder()` with `get_shared_embedder()`
- In finally block (line 67-68): replace with `release_shared_embedder()`

**Modify**: `backend/app/slices/cti/clients/embedding_client.py`
- Remove `_model` class var, `_lock`, `_get_model()`, `_release_after_inference()` (lines 16-17, 40-61)
- Import `get_shared_embedder, release_shared_embedder` from `app.core.embedding.shared_embedder`
- In `embed_text()` (line 27): replace `self._get_model()` with `get_shared_embedder()`
- In `vector_dimension()` (line 36): same replacement
- In finally block (line 32-33): replace with `release_shared_embedder()`

---

### 3B. FP16 Enforcement for GPU Models

**Problem**: `hf_torch_dtype: str = "float32"` in config (line 56) is NEVER actually used by any model loader. All loaders call `SentenceTransformer(name, device=dev)` without dtype.

**Fix**: Pass `torch_dtype` explicitly in each GPU model loader. CPU models stay FP32 (FP16 offers no benefit on CPU and can be slower).

**Modify**: `backend/app/slices/chatbot/rag/embedding.py` — `QueryEmbeddingService._get_model()` (line 56-63)
```python
# Before:
QueryEmbeddingService._model = SentenceTransformer(self.model_name, device=device)
# After:
import torch
dtype = torch.float16 if device == "cuda" else torch.float32
QueryEmbeddingService._model = SentenceTransformer(
    self.model_name, device=device, model_kwargs={"torch_dtype": dtype}
)
```

**Modify**: `backend/app/slices/chatbot/rag/rerank.py` — `RerankService._get_model()` (line 100-115)
```python
# Before:
RerankService._model = CrossEncoder(self.model_name, device=device, max_length=512, trust_remote_code=True)
# After:
import torch
dtype = torch.float16 if device == "cuda" else torch.float32
RerankService._model = CrossEncoder(
    self.model_name, device=device, max_length=512, trust_remote_code=True,
    model_kwargs={"torch_dtype": dtype},
)
```

**Shared embedder** (new file above) already includes FP16 logic.

---

### 3C. CPU-Only Placement for Stage-3 Models

**Problem**: SecureBERT (~0.44GB), mDeBERTa (~0.34GB), AttackBERT (~0.44GB) all load on GPU via `resolve_device("auto")`, consuming ~1.22GB VRAM total. These are small models doing batch background work — CPU is adequate.

**Fix**: Add config setting `cti_stage3_device: str = "cpu"` and pass it through.

**Modify**: `backend/app/core/config.py`
- Add: `cti_stage3_device: str = "cpu"` (after line 174)

**Modify**: `backend/app/slices/cti/clients/securebert_client.py` — `_get_pipeline()` (line 144-168)
- Change line 152: `preferred = "cpu" if SecureBertClient._force_cpu else self.device`
  → `preferred = settings.cti_stage3_device if not SecureBertClient._force_cpu else "cpu"`
- This way the config controls placement, and _force_cpu still works as safety fallback.

**Modify**: `backend/app/slices/cti/clients/classifier_client.py` — `_get_pipeline()` (line 111-127)
- Same pattern: `preferred = settings.cti_stage3_device if not ClassifierClient._force_cpu else "cpu"`

**Modify**: `backend/app/slices/cti/clients/attack_bert_client.py` — `_get_model()` (line 102-126)
- Change line 114: `device_str = resolve_device(self.device)`
  → `device_str = resolve_device(settings.cti_stage3_device)`

---

### 3D. Single Worker Process

**Problem**: `DRAMATIQ_PROCESSES=2` means every model is loaded twice (separate OS processes). Each gets its own VRAM allocation.

**Fix**: 
- `.env.example` line 63: `DRAMATIQ_PROCESSES=2` → `DRAMATIQ_PROCESSES=1`
- `.env.example` line 64: `DRAMATIQ_THREADS=4` → `DRAMATIQ_THREADS=8`
- `docker/docker-compose.yml` default command: update default from `--processes 2 --threads 4` to `--processes 1 --threads 8` if explicitly set there

Rationale: Most worker tasks are I/O-bound (HTTP calls, DB queries, Ollama inference). 8 threads handles concurrency well. 1 process eliminates model duplication.

---

### 3E. Remove Eager Warmup → Lazy-Load Only

**Problem**: Both web and worker processes eagerly load all models at startup, spiking VRAM before any work arrives.

**Fix**: Remove eager warmup. All models lazy-load via existing singleton patterns on first use.

**Modify**: `backend/app/tasks.py`
- Remove lines 8-12 (startup_warmup imports)
- Remove lines 19-55 (`_background_warmup()` function)
- Remove lines 58-60 (`mark_model_warmup_started()` and thread start)
- Keep: broker import (line 6), worker imports (lines 13-14), logger (line 16)

**Modify**: `backend/app/slices/cti/workers/extract_tasks.py`
- Remove line 14: `from app.core.startup_warmup import wait_for_model_warmup`
- Remove lines 200-208: warmup wait + timeout raise
- Models will lazy-load inside `_build_orchestrator()` on first `.extract()` / `.classify()` / `.embed_texts()` call. The singleton pattern in each client already handles this safely.

**Modify**: `backend/app/slices/chatbot/runtime.py`
- Change `warmup_chatbot_runtime()` to be a no-op (keep function signature for backward compat):
```python
async def warmup_chatbot_runtime() -> None:
    """Models lazy-load on first chatbot request. Startup warmup disabled."""
    logger.info("chatbot_warmup_skipped_lazy_load_mode")
```

**Modify**: `backend/app/core/config.py`
- Change line 56: `hf_torch_dtype: str = "float32"` → `hf_torch_dtype: str = "float16"`
- Change line 74: `model_warmup_on_startup: bool = True` → `model_warmup_on_startup: bool = False`
- Change line 99: `chatbot_enable_startup_warmup: bool = True` → `chatbot_enable_startup_warmup: bool = False`

**Note**: `startup_warmup.py` module stays. `wait_for_model_warmup()` returns True immediately when `mark_model_warmup_started()` was never called (line 37-38), so any leftover callers are safe.

---

### 3F. HTTP Connection Pool Fix

**Problem**: `chatbot_http_max_connections: 80` is 10× the concurrency semaphore of 8.

**Fix**:
- `backend/app/core/config.py` line 94: `chatbot_http_max_connections: int = 80` → `12`
- `backend/app/core/config.py` line 95: `chatbot_http_keepalive_connections: int = 20` → `8`
- `.env.example` lines 122-123: update to match

---

### 3G. Ollama Context Window Reduction

**Problem**: Default qwen3:4b context is 32k tokens. KV cache for 32k costs ~1.2-1.4GB VRAM. Architecture extraction and chatbot rarely need >4k tokens.

**Fix**: Add `ollama_num_ctx: int = 4096` to config, pass in Ollama requests.

**Modify**: `backend/app/core/config.py`
- Add: `ollama_num_ctx: int = 4096` (after `ollama_timeout_seconds`)

**Modify**: `backend/app/slices/architecture/services/llm_json.py` — `build_ollama_requests()` (line 164-168)
```python
common = {
    "model": model_name,
    "stream": False,
    "options": {
        "temperature": temperature,
        "num_ctx": settings.ollama_num_ctx,  # ADD THIS
    },
}
```

**Modify**: `backend/app/slices/chatbot/infrastructure/ollama_client.py`
- Add `num_ctx` to the options dict in the generate/chat request payloads (wherever Ollama request bodies are built).

---

### 3H. Business Gating — No Changes Needed

**Chatbot** — Already gated by `ArchitectureAccessGuard` at `backend/app/slices/chatbot/security/access_guard.py:23-49`. Streams a friendly "please upload your document" message when not ready. **Keep current behavior** (user confirmed).

**CTI Pipeline** — Already has stage-level gating (terminal status checks prevent re-processing). Each stage validates its input came from the previous stage. CTI ingests external threat feeds independently of architecture document. **No changes needed** (user confirmed).

**Remediation** — Already validates article enrichment status in `generation_service.py`. No changes needed.

---

## 4. Implementation Order

Changes are ordered by dependency. Steps within a group can be done in parallel.

### Phase 1: Configuration & Infrastructure (no model code changes)
1. **Config defaults** — `config.py`: FP16, warmup off, HTTP pool, cti_stage3_device, ollama_num_ctx
2. **Worker topology** — `.env.example` + `docker-compose.yml`: 1 process, 8 threads
3. **.env.example** — Update all changed defaults

### Phase 2: Shared Embedder (eliminates bge-m3 duplication)
4. **Create** `backend/app/core/embedding/__init__.py` (empty)
5. **Create** `backend/app/core/embedding/shared_embedder.py` (shared singleton with FP16)
6. **Modify** `backend/app/slices/architecture/services/embedding_service.py` (use shared embedder)
7. **Modify** `backend/app/slices/cti/clients/embedding_client.py` (use shared embedder)

### Phase 3: FP16 for Web Process Models
8. **Modify** `backend/app/slices/chatbot/rag/embedding.py` (FP16 for QueryEmbeddingService)
9. **Modify** `backend/app/slices/chatbot/rag/rerank.py` (FP16 for RerankService)

### Phase 4: CPU Placement for Stage-3 Models
10. **Modify** `backend/app/slices/cti/clients/securebert_client.py` (force CPU)
11. **Modify** `backend/app/slices/cti/clients/classifier_client.py` (force CPU)
12. **Modify** `backend/app/slices/cti/clients/attack_bert_client.py` (force CPU)

### Phase 5: Warmup Removal
13. **Modify** `backend/app/tasks.py` (remove background warmup thread)
14. **Modify** `backend/app/slices/cti/workers/extract_tasks.py` (remove warmup wait gate)
15. **Modify** `backend/app/slices/chatbot/runtime.py` (make warmup a no-op)

### Phase 6: Ollama Optimizations
16. **Modify** `backend/app/slices/architecture/services/llm_json.py` (add num_ctx)
17. **Modify** `backend/app/slices/chatbot/infrastructure/ollama_client.py` (add num_ctx)

### Phase 7: Business Gating — NO CHANGES
Already implemented correctly. Chatbot streams friendly message, CTI uses stage gating.

---

## 5. Files Changed Summary

| # | File | Action | Category |
|---|------|--------|----------|
| 1 | `backend/app/core/config.py` | Modify | Config |
| 2 | `backend/.env.example` | Modify | Config |
| 3 | `docker/docker-compose.yml` | Modify | Infra |
| 4 | `backend/app/core/embedding/__init__.py` | **Create** | Dedup |
| 5 | `backend/app/core/embedding/shared_embedder.py` | **Create** | Dedup |
| 6 | `backend/app/slices/architecture/services/embedding_service.py` | Modify | Dedup |
| 7 | `backend/app/slices/cti/clients/embedding_client.py` | Modify | Dedup |
| 8 | `backend/app/slices/chatbot/rag/embedding.py` | Modify | FP16 |
| 9 | `backend/app/slices/chatbot/rag/rerank.py` | Modify | FP16 |
| 10 | `backend/app/slices/cti/clients/securebert_client.py` | Modify | CPU |
| 11 | `backend/app/slices/cti/clients/classifier_client.py` | Modify | CPU |
| 12 | `backend/app/slices/cti/clients/attack_bert_client.py` | Modify | CPU |
| 13 | `backend/app/tasks.py` | Modify | Warmup |
| 14 | `backend/app/slices/cti/workers/extract_tasks.py` | Modify | Warmup |
| 15 | `backend/app/slices/chatbot/runtime.py` | Modify | Warmup |
| 16 | `backend/app/slices/architecture/services/llm_json.py` | Modify | Ollama |
| 17 | `backend/app/slices/chatbot/infrastructure/ollama_client.py` | Modify | Ollama |
| — | Business gating | No changes | Already implemented |

---

## 6. Verification

### Smoke Test Sequence
1. **Start services**: `docker compose up` — verify no model loading in startup logs (no "model_loaded" or "warmup" log lines at boot)
2. **Check VRAM**: `nvidia-smi` — only Ollama daemon should use VRAM initially (~0.5GB idle or 0 if no model loaded)
3. **Upload architecture document**: POST to `/api/v1/architecture/upload` — triggers worker pipeline. Watch logs for:
   - bge-m3 FP16 lazy-load on Stage 5 (embed_and_upsert)
   - Ollama call with `num_ctx: 4096` in Stage 2 (classify)
   - `nvidia-smi` should show ~1.1GB (bge-m3) + ~3GB (Ollama) = ~4.1GB
4. **Trigger CTI ingestion**: POST to `/api/v1/cti/ingest` — watch logs for:
   - SecureBERT loads on **CPU** (log: `forced_cpu` or device=cpu)
   - mDeBERTa loads on **CPU**
   - AttackBERT loads on **CPU**
   - Stage-5 uses SAME bge-m3 instance (no second model load log)
   - `nvidia-smi` should NOT increase from bge-m3 load
5. **Chatbot without document**: POST to `/api/v1/chat/sessions/{id}/messages` — should get HTTP 422 (not a streamed message)
6. **Chatbot with document**: After architecture completes, send chat message:
   - QueryEmbeddingService lazy-loads bge-m3 FP16 (~1.1GB)
   - RerankService lazy-loads bge-reranker FP16 (~0.55GB)
   - Total VRAM: ~1.65GB (web) + ~1.1GB (worker bge-m3) + ~3GB (Ollama) = ~5.75GB
7. **Final VRAM check**: `nvidia-smi` should show ~5.5-6.5GB total across all processes

### Unit Tests
- Test `get_shared_embedder()` returns same instance on repeated calls
- Test `EmbeddingClient.embed_text()` uses shared embedder
- Test `embed_and_upsert()` uses shared embedder
- Test Stage-3 clients load on CPU (mock `resolve_device` to verify "cpu" is passed)

---

## 7. Decisions Made

1. **CTI gating**: Each CTI stage validates its own prerequisites (already implemented). CTI runs independently of architecture document.
2. **Chatbot rejection**: Keep current friendly stream message behavior when architecture document isn't ready.
