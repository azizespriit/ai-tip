"""IOC whitelist checking with reason tracking."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

from app.slices.cti.enums import IocType


@dataclass(slots=True, frozen=True)
class WhitelistResult:
    """Outcome of the whitelist check for a single IOC."""

    is_whitelisted: bool
    reason: str | None = None


class IocWhitelistService:
    """Checks IOC values against configurable whitelist sets and provides reasons."""

    def __init__(
        self,
        *,
        whitelist_domains: set[str],
        whitelist_ips: set[str],
        whitelist_email_domains: set[str],
    ) -> None:
        self.whitelist_domains = whitelist_domains
        self.whitelist_ips = whitelist_ips
        self.whitelist_email_domains = whitelist_email_domains

    def check(self, *, ioc_type: IocType, value: str) -> WhitelistResult:
        lowered = value.lower()

        if ioc_type == IocType.DOMAIN:
            if lowered in self.whitelist_domains:
                return WhitelistResult(is_whitelisted=True, reason=f"domain_whitelist:{lowered}")
            return WhitelistResult(is_whitelisted=False)

        if ioc_type == IocType.IPV4:
            if value in self.whitelist_ips:
                return WhitelistResult(is_whitelisted=True, reason=f"ip_whitelist:{value}")
            return WhitelistResult(is_whitelisted=False)

        if ioc_type == IocType.EMAIL:
            _, _, domain = lowered.partition("@")
            if domain and domain in self.whitelist_email_domains:
                return WhitelistResult(is_whitelisted=True, reason=f"email_domain_whitelist:{domain}")
            return WhitelistResult(is_whitelisted=False)

        if ioc_type == IocType.URL:
            try:
                host = (urlsplit(value).hostname or "").lower()
            except Exception:  # noqa: BLE001
                host = ""
            if host in self.whitelist_domains:
                return WhitelistResult(is_whitelisted=True, reason=f"url_host_whitelist:{host}")
            return WhitelistResult(is_whitelisted=False)

        return WhitelistResult(is_whitelisted=False)
