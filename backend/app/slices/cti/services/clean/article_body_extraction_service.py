"""Editorial body extraction for Stage-2 clean pipeline."""

from __future__ import annotations

from dataclasses import dataclass
import re

from bs4 import BeautifulSoup


CONTENT_KIND_HTML_ARTICLE = "html_article"
CONTENT_KIND_RSS_SUMMARY = "rss_summary_only"
CONTENT_KIND_API_PAYLOAD = "structured_api_payload"
CONTENT_KIND_POOR_CONTENT = "invalid_or_poor_content"

_WORD_RE = re.compile(r"\b[\w-]+\b", re.UNICODE)

# Fingerprints that identify CDN challenge / anti-bot pages.
_CHALLENGE_FINGERPRINTS = (
    "/cdn-cgi/challenge-platform",
    "cf-chl-bypass",
    "window._cf_chl_opt",
    "challenges.cloudflare.com",
    "cf-turnstile",
)


def _word_count(text: str) -> int:
    return len(_WORD_RE.findall(text or ""))


@dataclass(slots=True)
class ExtractionResult:
    text: str
    content_kind: str
    cleaner_used: str
    fallback_path: list[str]


class ArticleBodyExtractionService:
    def detect_content_kind(
        self,
        *,
        raw_content: str | None,
        summary: str | None,
        raw_payload: dict | None,
        content_type: str | None,
    ) -> str:
        content_type_l = (content_type or "").lower()
        body = (raw_content or "").strip()
        summary_text = (summary or "").strip()

        if raw_payload or "application/json" in content_type_l:
            return CONTENT_KIND_API_PAYLOAD

        # Safety net: if the body is a CDN challenge page that leaked through
        # Stage 1, treat it as poor content so the summary fallback can kick in.
        body_lower = body.lower()
        if body and any(fp in body_lower for fp in _CHALLENGE_FINGERPRINTS):
            # If we have a usable summary, prefer it over the challenge HTML.
            if summary_text and _word_count(summary_text) >= 20:
                return CONTENT_KIND_RSS_SUMMARY
            return CONTENT_KIND_POOR_CONTENT

        if body and ("<html" in body_lower or "<body" in body_lower or "<article" in body_lower):
            return CONTENT_KIND_HTML_ARTICLE
        if body and any(tag in body_lower for tag in ("<p", "<div", "<h1", "<h2", "<li")):
            return CONTENT_KIND_HTML_ARTICLE
        if summary_text and not body:
            return CONTENT_KIND_RSS_SUMMARY
        if summary_text and _word_count(summary_text) >= 20:
            return CONTENT_KIND_RSS_SUMMARY
        return CONTENT_KIND_POOR_CONTENT

    def extract(
        self,
        *,
        content_kind: str,
        raw_content: str | None,
        summary: str | None,
    ) -> ExtractionResult:
        if content_kind == CONTENT_KIND_RSS_SUMMARY:
            return ExtractionResult(
                text=(summary or "").strip(),
                content_kind=content_kind,
                cleaner_used="rss_summary",
                fallback_path=["rss_summary"],
            )
        if content_kind != CONTENT_KIND_HTML_ARTICLE:
            return ExtractionResult(
                text="",
                content_kind=content_kind,
                cleaner_used="none",
                fallback_path=[],
            )

        html = (raw_content or "").strip()
        path: list[str] = []

        text = self._extract_with_trafilatura(html)
        path.append("trafilatura")
        if _word_count(text) >= 80:
            return ExtractionResult(text=text, content_kind=content_kind, cleaner_used="trafilatura", fallback_path=path)

        text = self._extract_with_readability(html)
        path.append("readability-lxml")
        if _word_count(text) >= 80:
            return ExtractionResult(
                text=text,
                content_kind=content_kind,
                cleaner_used="readability-lxml",
                fallback_path=path,
            )

        text = self._extract_with_dom(html)
        path.append("dom-fallback")
        return ExtractionResult(text=text, content_kind=content_kind, cleaner_used="dom-fallback", fallback_path=path)

    def _extract_with_trafilatura(self, html: str) -> str:
        try:
            import trafilatura  # type: ignore[import-not-found]
        except Exception:  # noqa: BLE001
            return ""

        try:
            extracted = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=True,
                include_links=False,
                include_formatting=True,
                favor_recall=True,
            )
            return (extracted or "").strip()
        except Exception:  # noqa: BLE001
            return ""

    def _extract_with_readability(self, html: str) -> str:
        try:
            from readability import Document  # type: ignore[import-not-found]
        except Exception:  # noqa: BLE001
            return ""

        try:
            cleaned = Document(html).summary(html_partial=True)
            soup = BeautifulSoup(cleaned, "lxml")
            return self._text_from_soup(soup)
        except Exception:  # noqa: BLE001
            return ""

    def _extract_with_dom(self, html: str) -> str:
        soup = BeautifulSoup(html, "lxml")
        for tag in ("script", "style", "noscript", "header", "footer", "nav", "aside", "form"):
            for node in soup.find_all(tag):
                node.decompose()
        return self._text_from_soup(soup)

    def _text_from_soup(self, soup: BeautifulSoup) -> str:
        blocks: list[str] = []
        for element in soup.find_all(["h1", "h2", "h3", "p", "li", "pre", "code"]):
            text = element.get_text(" ", strip=True)
            if text:
                blocks.append(text)
        if not blocks:
            return soup.get_text(" ", strip=True)
        return "\n\n".join(blocks)
