"""Ingestion trigger handler."""

from __future__ import annotations

from app.slices.cti.schemas import IngestTriggerRequest, IngestTriggerResponse
from app.slices.cti.services.orchestration import IngestionOrchestrator
from app.slices.cti.workers.ingestion_tasks import run_cti_source_fetch


def trigger_ingestion(
    payload: IngestTriggerRequest,
    orchestrator: IngestionOrchestrator,
) -> IngestTriggerResponse:
    source_ids: list = []
    if payload.source_id is not None:
        source_ids = [payload.source_id]
    else:
        source_ids = orchestrator.get_due_source_ids()

    for source_id in source_ids:
        run_cti_source_fetch.send(str(source_id))

    return IngestTriggerResponse(
        message="Stage-1 ingestion dispatch complete",
        enqueued_sources=len(source_ids),
        source_ids=source_ids,
    )
