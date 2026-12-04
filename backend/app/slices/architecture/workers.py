"""Dramatiq actors for architecture slice.

No Celery usage allowed in this project.
"""

from __future__ import annotations

from pathlib import Path
from threading import Thread
from time import perf_counter
from uuid import UUID

import dramatiq
import structlog

from app.core.config import settings
from app.core.db.session import SessionLocal
from app.core.embedding.shared_embedder import get_shared_embedder
from app.core.infrastructure.cache.redis_client import redis_client
from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401
from app.slices.architecture.constants import (
    LOCK_TTL_SECONDS,
    STAGE_CLASSIFY,
    STAGE_EMBED_UPSERT,
    STAGE_EXTRACT_TEXT,
    STAGE_FINALIZE,
    STATUS_ANALYZING,
    STATUS_COMPLETED,
    STATUS_COMPLETED_PARTIAL,
    STATUS_EMBEDDING,
    STATUS_EXTRACTING,
    STATUS_FAILED,
)
from app.slices.architecture.repository import ArchitectureDocumentMissingError, ArchitectureRepository
from app.slices.architecture.pathing import resolve_architecture_path
from app.slices.architecture.services.embedding_service import embed_and_upsert
from app.slices.architecture.services.qwen_pipeline import run_qwen_staged_extraction
from app.slices.architecture.services.text_ingestion import chunk_text, extract_text
from app.slices.architecture.services.text_utils import summarize_warnings


logger = structlog.get_logger(__name__)


@dramatiq.actor(
    max_retries=0,
    queue_name=settings.dramatiq_architecture_queue,
    time_limit=1_800_000,  # 30 minutes for multi-stage LLM + embedding pipeline.
)
def process_architecture_document(document_id: str) -> None:
    lock_key = f"architecture:process:{document_id}"
    lock_acquired = redis_client.set(lock_key, "1", nx=True, ex=LOCK_TTL_SECONDS)
    if not lock_acquired:
        logger.info("architecture_processing_skipped_lock", document_id=document_id)
        return

    t_pipeline_start = perf_counter()

    db = SessionLocal()
    repository = ArchitectureRepository(db)
    warnings: list[str] = []

    try:
        document = repository.get_document_by_id(UUID(document_id))
        if document is None:
            logger.warning("architecture_document_missing", document_id=document_id)
            return

        # Bind document-level fields to all subsequent log calls in this pipeline run.
        log = logger.bind(
            document_id=document_id,
            user_id=str(document.user_id),
            filename=document.original_filename,
            size_bytes=document.file_size_bytes,
            mime_type=document.mime_type,
        )

        log.info("architecture_processing_started")

        # This actor can be requeued for the same document_id; clear stale graph before a fresh extraction run.
        repository.delete_profile_by_document_id(document.id)

        # ── Stage 1: Extract text ─────────────────────────────────────────────
        repository.update_document_state(
            document,
            status=STATUS_EXTRACTING,
            stage=STAGE_EXTRACT_TEXT,
            progress_percent=20,
            clear_error=True,
        )

        log.info("architecture_stage_extract_text_started")
        t_stage = perf_counter()

        raw_text = extract_text(resolve_architecture_path(document.file_path), document.mime_type)
        if not raw_text.strip():
            raise ValueError("No extractable text found in uploaded file")

        log.info(
            "architecture_stage_extract_text_completed",
            char_count=len(raw_text),
            elapsed_ms=round((perf_counter() - t_stage) * 1000),
        )

        # ── Pre-warm bge-m3 in background while LLM extraction runs ────────
        # The cold load takes ~70s on Windows volume mounts.  By starting it
        # now, it finishes during the ~97s LLM phase → zero extra wait later.
        embedder_thread = Thread(target=get_shared_embedder, daemon=True)
        embedder_thread.start()
        log.info("architecture_embedder_preload_started")

        # ── Stage 2: Classify + Zone extraction + Asset extraction (merged) ──
        log.info("architecture_stage_extraction_started")
        t_stage = perf_counter()

        def on_stage_change(stage_name: str, progress_percent: int) -> None:
            log.debug(
                "architecture_pipeline_stage_transition",
                stage=stage_name,
                progress_percent=progress_percent,
            )
            repository.update_document_state(
                document,
                status=STATUS_ANALYZING,
                stage=stage_name,
                progress_percent=progress_percent,
            )

        (
            canonical_profile_dict,
            document_class,
            class_confidence,
            extraction_warnings,
            extraction_partial,
        ) = run_qwen_staged_extraction(
            raw_text,
            on_stage_change=on_stage_change,
            stage_classify=STAGE_CLASSIFY,
        )
        warnings.extend(extraction_warnings)

        log.info(
            "architecture_stage_extraction_completed",
            document_class=document_class,
            class_confidence=round(class_confidence, 4) if class_confidence is not None else None,
            extraction_partial=extraction_partial,
            extraction_warnings_count=len(extraction_warnings),
            elapsed_ms=round((perf_counter() - t_stage) * 1000),
        )

        repository.update_document_state(
            document,
            raw_text=raw_text,
            document_class=document_class,
            document_class_confidence=class_confidence,
        )

        # ── Stage 3: Build profile graph ─────────────────────────────────────
        # Derive confidence from actual extraction results, not just classification.
        if canonical_profile_dict is not None:
            zone_count = len(canonical_profile_dict.get("zones", []))
            asset_count = len(canonical_profile_dict.get("assets", []))
            has_content = zone_count > 0 and asset_count > 0
            content_penalty = 0.0 if has_content else 0.4
        else:
            content_penalty = 0.5
        partial_penalty = 0.15 if extraction_partial else 0.0
        profile_confidence = max(0.0, min(1.0, class_confidence - partial_penalty - content_penalty))
        if canonical_profile_dict is not None:
            repository.replace_profile_graph(
                document_id=document.id,
                user_id=document.user_id,
                profile_payload=canonical_profile_dict,
            )
            try:
                from app.slices.scoring.workers import recalculate_user_scores

                recalculate_user_scores.send(
                    user_id=str(document.user_id),
                    trigger="architecture_profile_reupload",
                )
            except Exception:  # noqa: BLE001
                log.exception("architecture_scoring_recalc_dispatch_failed")
            log.info(
                "architecture_stage_profile_graph_stored",
                profile_confidence=round(profile_confidence, 4),
                zones=len(canonical_profile_dict.get("zones", [])),
                assets=len(canonical_profile_dict.get("assets", [])),
                flows=len(canonical_profile_dict.get("flows", [])),
            )
        else:
            warnings.append("Profile extraction did not return a valid canonical payload — no zones/assets found in document")
            extraction_partial = True
            log.warning(
                "architecture_stage_profile_graph_missing",
                hint="Document may not contain recognizable architecture zones",
            )

        # ── Stage 4: Chunk text ───────────────────────────────────────────────
        chunks = chunk_text(raw_text)
        if not chunks:
            warnings.append("No chunks generated from extracted text")
            log.warning("architecture_stage_chunking_no_chunks")
        else:
            log.info("architecture_stage_chunking_completed", chunks_count=len(chunks))

        repository.replace_chunks(document_id=document.id, chunks=chunks)

        repository.update_document_state(
            document,
            status=STATUS_EMBEDDING,
            stage=STAGE_EMBED_UPSERT,
            progress_percent=75,
            profile_confidence=profile_confidence,
            warnings_count=len(warnings),
            warning_summary=summarize_warnings(warnings),
        )

        # ── Stage 5: Embed & upsert ───────────────────────────────────────────
        # Ensure the background bge-m3 preload has finished before embedding.
        embedder_thread.join()
        chunks_embedded = False
        if chunks:
            log.info("architecture_stage_embed_started", chunks_count=len(chunks))
            t_stage = perf_counter()
            try:
                points_by_chunk_index = embed_and_upsert(
                    user_id=str(document.user_id),
                    document_id=str(document.id),
                    chunks=chunks,
                )
                repository.set_chunk_point_ids(
                    document_id=document.id,
                    point_ids_by_chunk_index=points_by_chunk_index,
                )
                chunks_embedded = True
                log.info(
                    "architecture_stage_embed_completed",
                    points_upserted=len(points_by_chunk_index),
                    elapsed_ms=round((perf_counter() - t_stage) * 1000),
                )
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"Embedding pipeline failed: {exc}")
                log.warning(
                    "architecture_stage_embed_failed",
                    error=str(exc),
                    elapsed_ms=round((perf_counter() - t_stage) * 1000),
                )
        else:
            log.debug("architecture_stage_embed_skipped_no_chunks")

        # ── Finalize ──────────────────────────────────────────────────────────
        final_status = STATUS_COMPLETED
        if warnings or extraction_partial or not chunks_embedded:
            final_status = STATUS_COMPLETED_PARTIAL

        repository.update_document_state(
            document,
            status=final_status,
            stage=STAGE_FINALIZE,
            progress_percent=100,
            warnings_count=len(warnings),
            warning_summary=summarize_warnings(warnings),
            chunks_embedded=chunks_embedded,
            profile_confidence=profile_confidence,
        )

        log.info(
            "architecture_processing_completed",
            final_status=final_status,
            chunks_embedded=chunks_embedded,
            warnings_count=len(warnings),
            profile_confidence=round(profile_confidence, 4),
            total_elapsed_ms=round((perf_counter() - t_pipeline_start) * 1000),
        )

    except ArchitectureDocumentMissingError:
        db.rollback()
        logger.info("architecture_processing_aborted_document_missing", document_id=document_id)
    except Exception as exc:  # noqa: BLE001
        elapsed_ms = round((perf_counter() - t_pipeline_start) * 1000)
        logger.exception(
            "architecture_processing_failed",
            document_id=document_id,
            error=str(exc),
            elapsed_ms=elapsed_ms,
        )
        db.rollback()
        document = repository.get_document_by_id(UUID(document_id))
        if document is not None:
            try:
                repository.update_document_state(
                    document,
                    status=STATUS_FAILED,
                    stage=STAGE_FINALIZE,
                    progress_percent=100,
                    error_message=str(exc),
                    warnings_count=len(warnings),
                    warning_summary=summarize_warnings(warnings),
                    chunks_embedded=False,
                )
            except Exception:  # noqa: BLE001
                db.rollback()
                logger.exception("architecture_processing_failed_terminal", document_id=document_id)
    finally:
        db.close()
        redis_client.delete(lock_key)
