"""IOC pipeline orchestrator: refang → extract → normalise → validate → whitelist → deduplicate."""

from __future__ import annotations

from app.slices.cti.dto.extract_dto import IocRecord
from app.slices.cti.services.extract.ioc.ioc_extraction_service import IocExtractionService
from app.slices.cti.services.extract.ioc.ioc_normalization_service import IocNormalizationService
from app.slices.cti.services.extract.ioc.ioc_refang_service import IocRefangService
from app.slices.cti.services.extract.ioc.ioc_validation_service import IocValidationService
from app.slices.cti.services.extract.ioc.ioc_whitelist_service import IocWhitelistService


class IocDecisionService:
    """Runs the full IOC extraction pipeline and returns typed IocRecord list."""

    def __init__(
        self,
        *,
        refang_service: IocRefangService,
        extraction_service: IocExtractionService,
        normalization_service: IocNormalizationService,
        validation_service: IocValidationService,
        whitelist_service: IocWhitelistService,
    ) -> None:
        self.refang_service = refang_service
        self.extraction_service = extraction_service
        self.normalization_service = normalization_service
        self.validation_service = validation_service
        self.whitelist_service = whitelist_service

    def run(self, text: str) -> list[IocRecord]:
        refanged = self.refang_service.refang(text)
        candidates = self.extraction_service.extract(refanged)

        records: list[IocRecord] = []
        seen: set[tuple[str, str]] = set()

        for candidate in candidates:
            normalized = self.normalization_service.normalize(
                ioc_type=candidate.ioc_type,
                value=candidate.value,
            )
            if not normalized:
                continue

            dedup_key = (candidate.ioc_type.value, normalized)
            if dedup_key in seen:
                continue
            seen.add(dedup_key)

            is_valid = self.validation_service.is_valid(
                ioc_type=candidate.ioc_type,
                value=normalized,
            )
            if not is_valid:
                continue

            wl = self.whitelist_service.check(
                ioc_type=candidate.ioc_type,
                value=normalized,
            )

            records.append(
                IocRecord(
                    ioc_type=candidate.ioc_type,
                    raw_value=candidate.value,
                    normalized_value=normalized,
                    context=candidate.context,
                    confidence=candidate.confidence,
                    extraction_method=candidate.extraction_method,
                    is_valid=True,
                    is_whitelisted=wl.is_whitelisted,
                    whitelist_reason=wl.reason,
                    span_start=candidate.span_start,
                    span_end=candidate.span_end,
                )
            )
        return records
