"""API-source acquisition service for KEV/EPSS Stage-1 artifacts."""

from __future__ import annotations

from app.slices.cti.clients import EpssClient, KevClient
from app.slices.cti.dto.fetch_dto import RawArtifactCandidate
from app.slices.cti.enums import ContentKind
from app.slices.cti.exceptions import InvalidApiSubtypeError
from app.slices.cti.models import CtiSource


class ApiFetchService:
    def __init__(self, kev_client: KevClient, epss_client: EpssClient) -> None:
        self.kev_client = kev_client
        self.epss_client = epss_client

    def _fetch_kev(self, source: CtiSource) -> list[RawArtifactCandidate]:
        status_code, payload = self.kev_client.fetch(source.url)
        vulns = payload.get("vulnerabilities", []) if isinstance(payload, dict) else []

        candidates: list[RawArtifactCandidate] = []
        for item in vulns:
            cve = item.get("cveID")
            if not cve:
                continue
            candidates.append(
                RawArtifactCandidate(
                    source_item_id=f"kev:{cve}",
                    raw_url=source.url,
                    canonical_url=None,
                    title=f"KEV {cve}",
                    summary=item.get("shortDescription"),
                    raw_content=None,
                    raw_payload=item,
                    content_type=ContentKind.STRUCTURED_API_PAYLOAD,
                    http_status=status_code,
                    content_kind=ContentKind.STRUCTURED_API_PAYLOAD,
                    dispatch_to_stage2=False,
                )
            )
        return candidates

    def _fetch_epss(self, source: CtiSource) -> list[RawArtifactCandidate]:
        status_code, payload = self.epss_client.fetch(source.url)
        rows = payload.get("data", []) if isinstance(payload, dict) else []
        candidates: list[RawArtifactCandidate] = []

        for item in rows:
            cve = item.get("cve")
            if not cve:
                continue
            candidates.append(
                RawArtifactCandidate(
                    source_item_id=f"epss:{cve}",
                    raw_url=source.url,
                    canonical_url=None,
                    title=f"EPSS {cve}",
                    summary=None,
                    raw_content=None,
                    raw_payload=item,
                    content_type=ContentKind.STRUCTURED_API_PAYLOAD,
                    http_status=status_code,
                    content_kind=ContentKind.STRUCTURED_API_PAYLOAD,
                    dispatch_to_stage2=False,
                )
            )
        return candidates

    def fetch_source(self, source: CtiSource) -> list[RawArtifactCandidate]:
        if source.source_type != "api":
            raise InvalidApiSubtypeError(f"Source '{source.name}' is not an API source")
        if source.api_subtype == "kev":
            return self._fetch_kev(source)
        if source.api_subtype == "epss":
            return self._fetch_epss(source)
        raise InvalidApiSubtypeError(
            f"Source '{source.name}' must define api_subtype as 'kev' or 'epss' for API acquisition"
        )
