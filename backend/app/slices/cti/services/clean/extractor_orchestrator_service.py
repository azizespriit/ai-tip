"""Multi-extractor orchestration with candidate comparison for Stage-2."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from app.core.config import settings
from app.slices.cti.dto.clean_dto import ExtractionCandidate, ExtractionResult
from app.slices.cti.enums import ContentKind, ExtractionMethod

_WORD_RE = re.compile(r"\b[\w-]+\b", re.UNICODE)
_CTI_KEYWORDS = frozenset({
    "cve", "exploit", "ransomware", "malware", "phishing", "apt",
    "ioc", "command-and-control", "zero-day", "vulnerability",
    "backdoor", "threat", "intrusion", "payload", "botnet",
})


def _word_count(text: str) -> int:
    return len(_WORD_RE.findall(text or ""))


def _paragraph_count(text: str) -> int:
    return len([p for p in (text or "").split("\n\n") if p.strip()])


def _cti_density(text: str) -> float:
    words = [w.lower() for w in _WORD_RE.findall(text or "")]
    if not words:
        return 0.0
    return sum(1 for w in words if w in _CTI_KEYWORDS) / len(words)


def _score_candidate(wc: int, pc: int, cti: float) -> float:
    """Simple composite scoring of a candidate for comparison."""
    wc_norm = min(wc / 500.0, 1.0)
    pc_norm = min(pc / 8.0, 1.0)
    return wc_norm * 0.5 + pc_norm * 0.2 + min(cti * 20, 1.0) * 0.3


def _make_candidate(method: ExtractionMethod, text: str) -> ExtractionCandidate:
    wc = _word_count(text)
    pc = _paragraph_count(text)
    cti = _cti_density(text)
    return ExtractionCandidate(
        method=method,
        text=text,
        word_count=wc,
        paragraph_count=pc,
        score=_score_candidate(wc, pc, cti),
    )


class ExtractorOrchestratorService:
    """Run all extractors, compare candidates, select best."""

    def extract(
        self,
        *,
        content_kind: ContentKind,
        raw_content: str | None,
        summary: str | None,
    ) -> ExtractionResult:
        if content_kind == ContentKind.RSS_SUMMARY_ONLY:
            text = (summary or "").strip()
            candidate = _make_candidate(ExtractionMethod.RSS_PASSTHROUGH, text)
            return ExtractionResult(
                selected=candidate,
                candidates=[candidate],
                fallback_path=["rss_passthrough"],
                content_kind=content_kind,
            )

        if content_kind != ContentKind.HTML_ARTICLE:
            empty = _make_candidate(ExtractionMethod.DOM_HEURISTIC, "")
            return ExtractionResult(
                selected=empty,
                candidates=[empty],
                fallback_path=[],
                content_kind=content_kind,
            )

        html = (raw_content or "").strip()
        min_words = settings.cti_extractor_min_words
        candidates: list[ExtractionCandidate] = []
        path: list[str] = []

        # 1. Trafilatura
        traf_text = self._extract_with_trafilatura(html)
        traf = _make_candidate(ExtractionMethod.TRAFILATURA, traf_text)
        candidates.append(traf)
        path.append("trafilatura")
        if traf.word_count >= min_words:
            return ExtractionResult(
                selected=traf, candidates=candidates,
                fallback_path=path, content_kind=content_kind,
            )

        # 2. Readability
        read_text = self._extract_with_readability(html)
        read = _make_candidate(ExtractionMethod.READABILITY_LXML, read_text)
        candidates.append(read)
        path.append("readability-lxml")
        if read.word_count >= min_words:
            return ExtractionResult(
                selected=read, candidates=candidates,
                fallback_path=path, content_kind=content_kind,
            )

        # 3. DOM heuristic
        dom_text = self._extract_with_dom(html)
        dom = _make_candidate(ExtractionMethod.DOM_HEURISTIC, dom_text)
        candidates.append(dom)
        path.append("dom-heuristic")

        # Select best by composite score
        best = max(candidates, key=lambda c: c.score)
        return ExtractionResult(
            selected=best, candidates=candidates,
            fallback_path=path, content_kind=content_kind,
        )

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
