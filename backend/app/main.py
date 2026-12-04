import os
from typing import Callable

import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog

# Suppress noisy HuggingFace Hub network checks when models are cached locally.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("HF_HOME", "C:/AI/models/huggingface")

from .core.config import settings  # noqa: E402
from .core.infrastructure.logging import configure_logging  # noqa: E402
from .core.infrastructure.middleware import ExceptionMiddleware  # noqa: E402
from .healthcheck import check_postgres, check_qdrant, check_redis  # noqa: E402
from .slices import SLICE_ROUTERS  # noqa: E402
from .slices.chatbot.runtime import shutdown_chatbot_runtime, warmup_chatbot_runtime  # noqa: E402

configure_logging(settings.log_level)
logger = structlog.get_logger(__name__)

app = FastAPI(title="AI TIP Backend", version="1.0.0")
app.add_middleware(ExceptionMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

for slice_router in SLICE_ROUTERS:
    app.include_router(slice_router)


@app.on_event("startup")
async def startup_event() -> None:
    await warmup_chatbot_runtime()


@app.on_event("shutdown")
async def shutdown_event() -> None:
    await shutdown_chatbot_runtime()


def check_ollama() -> None:
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", settings.ollama_base_url).rstrip("/")
    response = requests.get(f"{ollama_base_url}/api/tags", timeout=3)
    if response.status_code != 200:
        raise RuntimeError(f"Ollama check failed with status {response.status_code}.")


def _check_hf_models() -> dict:
    from .core.infrastructure.ai.hf_registry import get_hf_registry

    return get_hf_registry().health_status()


def _run_check(fn: Callable[[], None]) -> dict:
    try:
        fn()
        return {"status": "healthy"}
    except Exception as exc:
        return {"status": "unhealthy", "error": str(exc)}


@app.get("/health")
def health() -> JSONResponse:
    checks = {
        "redis": _run_check(check_redis),
        "postgres": _run_check(check_postgres),
        "qdrant": _run_check(check_qdrant),
        "ollama": _run_check(check_ollama),
        "hf_models": _check_hf_models(),
    }

    # Add model download progress
    from .core.device import get_model_progress
    model_progress = get_model_progress()
    if model_progress:
        checks["model_progress"] = {
            "status": "downloading" if any(p["status"] in ["starting", "downloading", "retrying"] for p in model_progress.values()) else "completed",
            "models": model_progress
        }

    overall_healthy = all(
        value["status"] == "healthy"
        for key, value in checks.items()
        if key not in ["hf_models", "model_progress"]
    )
    payload = {
        "status": "healthy" if overall_healthy else "unhealthy",
        "checks": checks,
    }

    return JSONResponse(status_code=200 if overall_healthy else 503, content=payload)


@app.get("/health/models")
def health_models() -> JSONResponse:
    """Get detailed model loading progress and status."""
    from .core.device import get_model_progress
    model_progress = get_model_progress()
    
    # Calculate overall status
    if not model_progress:
        status = "no_models_loaded"
        message = "No models have been loaded yet"
    elif any(p["status"] == "failed" for p in model_progress.values()):
        status = "some_failed"
        message = "Some models failed to load"
    elif any(p["status"] in ["starting", "downloading", "retrying"] for p in model_progress.values()):
        status = "downloading"
        message = "Models are currently downloading"
    else:
        status = "completed"
        message = "All models loaded successfully"
    
    return JSONResponse(content={
        "status": status,
        "message": message,
        "models": model_progress,
        "total_models": len(model_progress),
        "completed_models": sum(1 for p in model_progress.values() if p["status"] == "completed"),
        "failed_models": sum(1 for p in model_progress.values() if p["status"] == "failed"),
        "downloading_models": sum(1 for p in model_progress.values() if p["status"] in ["starting", "downloading", "retrying"])
    })


@app.get("/")
def root() -> dict:
    logger.info("root_endpoint_called")
    return {
        "message": "Backend is running",
        "health": f"http://{settings.api_host}:{settings.api_port}/health",
    }
