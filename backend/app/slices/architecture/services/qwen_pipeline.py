"""Staged Qwen orchestration for architecture extraction."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
import json

from app.slices.architecture.services.context_slicer import slice_zone_local_context
from app.slices.architecture.services.extraction_constants import (
    MAX_GLOBAL_CONTEXT_CHARS,
    MAX_SHORT_CONTEXT_CHARS,
    STAGE_CLASSIFY_AND_ZONES,
    STAGE_EXTRACT_ZONE_ASSETS,
    STAGE_NORMALIZE_PROFILE,
    STAGE_RETRY_BUDGET,
)
from app.slices.architecture.services.extraction_models import (
    CandidateZone,
    CandidateZoneResult,
    ClassificationResult,
    ClassifyAndZonesResult,
    ZoneAssetsResult,
)
from app.slices.architecture.services.llm_json import call_qwen_json
from app.slices.architecture.services.normalization import (
    validate_candidate_zones,
    validate_normalized_profile,
    validate_zone_assets,
)
from app.slices.architecture.services.prompting import render_prompt


def _extract_single_zone(
    zone: CandidateZone, raw_text: str, all_zones: list[CandidateZone],
) -> tuple[dict | None, list[str], bool]:
    """Extract assets for one zone. Thread-safe — no shared mutable state."""
    zone_local_text, slice_warnings = slice_zone_local_context(raw_text, zone)
    zone_payload, zone_warnings, zone_partial = stage_zone_assets(
        zone=zone, zone_local_text=zone_local_text, raw_text=raw_text,
        all_zones=all_zones,
    )
    return zone_payload, slice_warnings + zone_warnings, zone_partial


def run_qwen_staged_extraction(
    raw_text: str,
    *,
    on_stage_change: Callable[[str, int], None] | None = None,
    stage_classify: str = "classify_document",
) -> tuple[dict | None, str, float, list[str], bool]:
    warnings: list[str] = []
    extraction_partial = False
    global_context = raw_text[:MAX_GLOBAL_CONTEXT_CHARS]

    # ── Merged stage: classify + zone extraction in ONE LLM call ──
    emit_stage(on_stage_change, STAGE_CLASSIFY_AND_ZONES, 30)
    classification, zones, global_meta, stage_warnings, merged_partial = stage_classify_and_zones(
        global_context, raw_text=raw_text,
    )
    warnings.extend(stage_warnings)
    extraction_partial = extraction_partial or merged_partial

    if classification is None:
        document_class = "unstructured"
        class_confidence = 0.0
    else:
        document_class = classification.document_type
        class_confidence = classification.confidence

    per_zone_assets: list[dict] = []
    if zones:
        emit_stage(on_stage_change, STAGE_EXTRACT_ZONE_ASSETS, 45)
        max_workers = min(len(zones), 4)
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(_extract_single_zone, zone, raw_text, zones): zone
                for zone in zones
            }
            for future in as_completed(futures):
                payload, zone_warnings, zone_partial = future.result()
                warnings.extend(zone_warnings)
                extraction_partial = extraction_partial or zone_partial
                if payload is not None:
                    per_zone_assets.append(payload)
        emit_stage(on_stage_change, STAGE_EXTRACT_ZONE_ASSETS, 65)

    emit_stage(on_stage_change, STAGE_NORMALIZE_PROFILE, 68)
    canonical_profile, stage_warnings, normalize_partial = stage_final_normalization(
        raw_text=raw_text,
        classification=classification,
        zones=zones,
        per_zone_assets=per_zone_assets,
        global_meta=global_meta,
    )
    warnings.extend(stage_warnings)
    extraction_partial = extraction_partial or normalize_partial

    return canonical_profile, document_class, class_confidence, warnings, extraction_partial


def stage_classify_and_zones(
    document_text: str,
    *,
    raw_text: str,
) -> tuple[ClassificationResult | None, list[CandidateZone], dict, list[str], bool]:
    """Merged classify + zone extraction in a single LLM call.

    Returns (classification, zones, global_meta, warnings, partial).
    global_meta contains technologies, security_controls, network_segmentation_notes, organization_name.
    """
    prompt = render_prompt("classify_and_zones", {"document_text": document_text})
    payload, warnings = call_qwen_json(
        "classify_and_zones", prompt, retries=STAGE_RETRY_BUDGET["classify_and_zones"],
    )

    classification: ClassificationResult | None = None
    zones: list[CandidateZone] = []
    global_meta: dict = {}

    if payload is None:
        warnings.append("Merged classify+zones stage failed; falling back to separate calls")
        return _fallback_separate_classify_and_zones(document_text, raw_text=raw_text, warnings=warnings)

    try:
        result = ClassifyAndZonesResult.model_validate(payload)
        classification = result.classification
        zones = result.zones
        global_meta = {
            "technologies": result.technologies,
            "security_controls": result.security_controls,
            "network_segmentation_notes": result.network_segmentation_notes,
            "organization_name": result.organization_name,
        }
    except Exception as exc:  # noqa: BLE001
        # Try partial recovery: maybe classification worked but zones didn't or vice versa
        warnings.append(f"Merged result validation failed ({exc}); attempting partial recovery")
        classification_data = payload.get("classification")
        if classification_data:
            try:
                classification = ClassificationResult.model_validate(classification_data)
            except Exception:  # noqa: BLE001
                pass
        zones_data = payload.get("zones")
        if isinstance(zones_data, list):
            try:
                result_zones = CandidateZoneResult.model_validate({"zones": zones_data})
                zones = result_zones.zones
            except Exception:  # noqa: BLE001
                pass
        # Recover global metadata even on partial failure
        global_meta = {
            "technologies": payload.get("technologies", []),
            "security_controls": payload.get("security_controls", []),
            "network_segmentation_notes": payload.get("network_segmentation_notes"),
            "organization_name": payload.get("organization_name"),
        }

    validated = validate_candidate_zones(zones, raw_text=raw_text, warnings=warnings) if zones else []

    # Retry with fallback hint if no zones were found
    if not validated:
        warnings.append("No zones found in merged call; retrying with fallback hint")
        fallback_prompt = (
            prompt
            + "\n\nIMPORTANT: If no explicit network zones are mentioned, "
            "treat the entire described architecture as a single zone "
            'named "default" with zone_type "internal".'
        )
        payload2, retry_warnings = call_qwen_json("classify_and_zones", fallback_prompt, retries=1)
        warnings.extend(retry_warnings)
        if payload2 is not None:
            try:
                zones_data = payload2.get("zones", [])
                if isinstance(zones_data, list):
                    result2 = CandidateZoneResult.model_validate({"zones": zones_data})
                    validated = validate_candidate_zones(result2.zones, raw_text=raw_text, warnings=warnings)
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"Fallback zone extraction validation failed: {exc}")
            # Also recover classification from retry if we didn't get it before
            if classification is None:
                try:
                    classification = ClassificationResult.model_validate(payload2.get("classification", {}))
                except Exception:  # noqa: BLE001
                    pass

    if classification is None:
        extraction_partial = True
        warnings.append("Classification could not be recovered; defaulting to unstructured")
    else:
        extraction_partial = False

    partial = extraction_partial or (len(validated) == 0 and len(zones) > 0)
    return classification, validated, global_meta, warnings, partial


def _fallback_separate_classify_and_zones(
    document_text: str,
    *,
    raw_text: str,
    warnings: list[str],
) -> tuple[ClassificationResult | None, list[CandidateZone], dict, list[str], bool]:
    """Fallback: run classify and zones as separate LLM calls if merged call fails."""
    classification, class_warnings = stage_document_classification(document_text)
    warnings.extend(class_warnings)

    document_class = classification.document_type if classification else "unstructured"
    zones, zone_warnings, zones_partial = stage_candidate_zones(
        document_text, document_class=document_class, raw_text=raw_text,
    )
    warnings.extend(zone_warnings)

    partial = (classification is None) or zones_partial
    return classification, zones, {}, warnings, partial


def stage_document_classification(document_text: str) -> tuple[ClassificationResult | None, list[str]]:
    prompt = render_prompt("classify", {"document_text": document_text})
    payload, warnings = call_qwen_json("classify", prompt, retries=STAGE_RETRY_BUDGET["classify"])
    if payload is None:
        warnings.append("Classification stage failed; defaulting to unstructured")
        return None, warnings

    try:
        result = ClassificationResult.model_validate(payload)
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"Classification schema validation failed: {exc}")
        return None, warnings

    return result, warnings


def stage_candidate_zones(
    document_text: str,
    *,
    document_class: str,
    raw_text: str,
) -> tuple[list[CandidateZone], list[str], bool]:
    prompt = render_prompt(
        "zones",
        {
            "document_text": document_text,
            "document_type": document_class,
        },
    )
    payload, warnings = call_qwen_json("zones", prompt, retries=STAGE_RETRY_BUDGET["zones"])
    if payload is None:
        warnings.append("Candidate zone extraction failed; using empty zone list")
        return [], warnings, True

    try:
        result = CandidateZoneResult.model_validate(payload)
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"Candidate zone schema validation failed: {exc}")
        return [], warnings, True

    validated = validate_candidate_zones(result.zones, raw_text=raw_text, warnings=warnings)

    # Retry once with a relaxed hint if no zones were found
    if not validated:
        warnings.append("No zones found on first attempt; retrying with fallback hint")
        fallback_prompt = (
            prompt
            + "\n\nIMPORTANT: If no explicit network zones are mentioned, "
            "treat the entire described architecture as a single zone "
            'named "default" with zone_type "internal".'
        )
        payload2, retry_warnings = call_qwen_json("zones", fallback_prompt, retries=1)
        warnings.extend(retry_warnings)
        if payload2 is not None:
            try:
                result2 = CandidateZoneResult.model_validate(payload2)
                validated = validate_candidate_zones(result2.zones, raw_text=raw_text, warnings=warnings)
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"Fallback zone extraction validation failed: {exc}")

    partial = len(validated) != len(result.zones)
    return validated, warnings, partial


def stage_zone_assets(
    *,
    zone: CandidateZone,
    zone_local_text: str,
    raw_text: str,
    all_zones: list[CandidateZone] | None = None,
) -> tuple[dict | None, list[str], bool]:
    # Build zone roster so the LLM knows what other zones exist
    other_zones_hint = ""
    if all_zones and len(all_zones) > 1:
        other_names = [f"- {z.name} ({z.zone_type})" for z in all_zones if z.zone_key != zone.zone_key]
        if other_names:
            other_zones_hint = (
                "\n\nOTHER ZONES in this architecture (do NOT extract assets for these):\n"
                + "\n".join(other_names)
            )

    prompt = render_prompt(
        "zone_assets",
        {
            "zone_key": zone.zone_key,
            "zone_name": zone.name,
            "zone_type": zone.zone_type,
            "zone_local_text": zone_local_text,
        },
    )
    if other_zones_hint:
        prompt = prompt + other_zones_hint
    payload, warnings = call_qwen_json("zone_assets", prompt, retries=STAGE_RETRY_BUDGET["zone_assets"])
    if payload is None:
        warnings.append(f"Zone extraction failed for '{zone.name}'")
        return None, warnings, True

    try:
        result = ZoneAssetsResult.model_validate(payload)
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"Zone asset schema validation failed for '{zone.name}': {exc}")
        return None, warnings, True

    validated = validate_zone_assets(
        zone=zone,
        result=result,
        raw_text=raw_text,
        zone_local_text=zone_local_text,
        warnings=warnings,
    )
    return validated, warnings, validated is None


def stage_final_normalization(
    *,
    raw_text: str,
    classification: ClassificationResult | None,
    zones: list[CandidateZone],
    per_zone_assets: list[dict],
    global_meta: dict | None = None,
) -> tuple[dict | None, list[str], bool]:
    warnings: list[str] = []

    # Primary path: deterministic Python assembly (instant, no LLM call).
    # Per-zone data is already Pydantic-validated, so this is reliable.
    assembled = _assemble_profile_from_zones(
        zones=zones,
        per_zone_assets=per_zone_assets,
        classification=classification,
        raw_text=raw_text,
        global_meta=global_meta or {},
    )
    if assembled is not None:
        profile_payload, assembly_warnings = validate_normalized_profile(assembled, raw_text=raw_text)
        warnings.extend(assembly_warnings)
        if profile_payload is not None:
            return profile_payload, warnings, bool(assembly_warnings)
        warnings.append("Python assembly failed validation; falling back to LLM normalization")

    # Fallback: LLM normalization only when Python assembly fails
    classification_json = (
        json.dumps(classification.model_dump(), ensure_ascii=True) if classification is not None else "{}"
    )
    zones_json = json.dumps({"zones": [zone.model_dump() for zone in zones]}, ensure_ascii=True)
    per_zone_assets_json = json.dumps(per_zone_assets, ensure_ascii=True)
    short_context = raw_text[:MAX_SHORT_CONTEXT_CHARS]

    prompt = render_prompt(
        "normalize",
        {
            "classification_json": classification_json,
            "zones_json": zones_json,
            "zone_assets_json_list": per_zone_assets_json,
            "document_summary_or_short_context": short_context,
        },
    )

    payload, llm_warnings = call_qwen_json("normalize", prompt, retries=1, extra_timeout=180)
    warnings.extend(llm_warnings)
    if payload is not None:
        profile_payload, normalize_warnings = validate_normalized_profile(payload, raw_text=raw_text)
        warnings.extend(normalize_warnings)
        if profile_payload is not None:
            return profile_payload, warnings, True
    warnings.append("Both Python assembly and LLM normalization failed")
    return None, warnings, True


def _assemble_profile_from_zones(
    *,
    zones: list[CandidateZone],
    per_zone_assets: list[dict],
    classification: ClassificationResult | None,
    raw_text: str,
    global_meta: dict | None = None,
) -> dict | None:
    """Assemble a canonical profile dict directly from validated zone + asset data without LLM.

    Includes cross-zone deduplication: if the same asset (by normalized name + type)
    appears in multiple zones, keep only the first occurrence.
    """
    if global_meta is None:
        global_meta = {}

    # Build zone id map: zone_key -> zone id (z1, z2, ...)
    zone_id_map: dict[str, str] = {}
    zones_out: list[dict] = []
    for i, zone in enumerate(zones, start=1):
        zone_id = f"z{i}"
        zone_id_map[zone.zone_key] = zone_id
        zones_out.append({
            "id": zone_id,
            "name": zone.name,
            "zone_type": zone.zone_type,
            "description": zone.description,
            "evidence": zone.evidence,
        })

    assets_out: list[dict] = []
    services_out: list[dict] = []
    asset_counter = 0
    service_counter = 0

    # Cross-zone dedup: track (normalized_name, asset_type) globally
    global_asset_seen: set[tuple[str, str]] = set()

    for zone_data in per_zone_assets:
        zone_key = zone_data.get("zone_key", "")
        zone_id = zone_id_map.get(zone_key)
        if zone_id is None:
            continue
        for asset in zone_data.get("assets", []):
            asset_name = asset.get("name", "")
            asset_type = asset.get("asset_type", "server")
            # Cross-zone dedup key: same asset name + type across different zones
            dedup_key = (asset_name.strip().lower(), asset_type.strip().lower())
            if dedup_key in global_asset_seen:
                continue
            global_asset_seen.add(dedup_key)

            asset_counter += 1
            asset_id = f"a{asset_counter}"
            assets_out.append({
                "id": asset_id,
                "zone_id": zone_id,
                "name": asset_name,
                "asset_type": asset_type,
                "vendor": asset.get("vendor"),
                "product": asset.get("product"),
                "version": asset.get("version"),
                "criticality": asset.get("criticality", "medium"),
                "evidence": asset.get("evidence", []),
            })
            for svc in asset.get("services", []):
                service_counter += 1
                services_out.append({
                    "id": f"s{service_counter}",
                    "asset_id": asset_id,
                    "service_name": svc.get("service_name", ""),
                    "protocol": svc.get("protocol"),
                    "port": svc.get("port"),
                    "is_exposed": svc.get("is_exposed", False),
                    "evidence": svc.get("evidence", []),
                })

    if not zones_out:
        return None

    org_name = global_meta.get("organization_name")
    arch_summary = None
    if classification is not None:
        signals = getattr(classification, "signals", None)
        if isinstance(signals, list) and signals:
            arch_summary = "; ".join(str(s) for s in signals[:3])

    technologies = global_meta.get("technologies", [])
    if not isinstance(technologies, list):
        technologies = []
    security_controls = global_meta.get("security_controls", [])
    if not isinstance(security_controls, list):
        security_controls = []
    network_segmentation_notes = global_meta.get("network_segmentation_notes")

    return {
        "organization_name": org_name,
        "architecture_summary": arch_summary,
        "technologies": technologies,
        "security_controls": security_controls,
        "network_segmentation_notes": network_segmentation_notes,
        "zones": zones_out,
        "assets": assets_out,
        "services": services_out,
    }


def emit_stage(callback: Callable[[str, int], None] | None, stage_name: str, progress_percent: int) -> None:
    if callback is None:
        return
    callback(stage_name, progress_percent)

