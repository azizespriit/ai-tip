"""Canonical URL normalization for Stage-1 deduplication."""

from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


TRACKING_PARAMS = frozenset({
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "utm_id", "utm_cid",
    "fbclid", "gclid", "gclsrc", "dclid", "msclkid",
    "igshid", "twclid", "yclid",
    "mc_cid", "mc_eid",
    "_ga", "_gl", "_hsenc", "_hsmi",
    "mkt_tok", "s_cid", "vgnextchannel",
    "ref", "ref_src", "ref_url",
})

TRACKING_PARAM_PREFIXES = (
    "utm_",
    "mc_",
    "_hs",
)


def normalize_url(raw_url: str | None) -> str | None:
    if raw_url is None:
        return None

    candidate = raw_url.strip()
    if not candidate:
        return None

    try:
        parsed = urlsplit(candidate)
    except ValueError:
        return candidate

    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()

    # Strip default ports
    if scheme == "http" and netloc.endswith(":80"):
        netloc = netloc[:-3]
    if scheme == "https" and netloc.endswith(":443"):
        netloc = netloc[:-4]

    # Normalize path
    path = parsed.path or "/"
    while "//" in path:
        path = path.replace("//", "/")
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")

    # Filter tracking params
    kept_query: list[tuple[str, str]] = []
    for key, value in parse_qsl(parsed.query, keep_blank_values=False):
        lowered = key.lower()
        if lowered in TRACKING_PARAMS:
            continue
        if any(lowered.startswith(prefix) for prefix in TRACKING_PARAM_PREFIXES):
            continue
        kept_query.append((key, value))
    kept_query.sort(key=lambda pair: (pair[0], pair[1]))
    query = urlencode(kept_query, doseq=True)

    # Strip fragment entirely — fragments are client-side and irrelevant for dedup
    return urlunsplit((scheme, netloc, path, query, ""))
