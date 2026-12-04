"""Document text extraction and chunking."""

from __future__ import annotations

from pathlib import Path
import re

import docx
import fitz


def extract_text(path: Path, mime_type: str) -> str:
    if mime_type == "application/pdf":
        return extract_pdf_text(path)
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return extract_docx_text(path)
    return path.read_text(encoding="utf-8", errors="ignore")


def extract_pdf_text(path: Path) -> str:
    texts: list[str] = []
    with fitz.open(path) as pdf_doc:
        for page in pdf_doc:
            texts.append(page.get_text("text"))
    return "\n".join(texts)


def extract_docx_text(path: Path) -> str:
    document = docx.Document(path)
    paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    return "\n".join(paragraphs)


def chunk_text(raw_text: str, *, target_words: int = 90, overlap_words: int = 25) -> list[dict]:
    """Split *raw_text* into overlapping chunks of roughly *target_words*.

    Overlap ensures that concepts split across chunk boundaries are still
    retrievable.  Paragraph boundaries are respected where possible.
    """
    paragraphs = [segment.strip() for segment in re.split(r"\n\s*\n", raw_text) if segment.strip()]
    if not paragraphs:
        return []

    # Flatten into sentences for finer-grained splitting.
    all_words: list[str] = []
    for paragraph in paragraphs:
        all_words.extend(paragraph.split())

    if not all_words:
        return []

    chunks: list[dict] = []
    start = 0
    chunk_index = 0

    while start < len(all_words):
        end = min(start + target_words, len(all_words))
        text = " ".join(all_words[start:end]).strip()
        if text:
            chunks.append(
                {
                    "chunk_index": chunk_index,
                    "chunk_text": text,
                    "token_count": max(1, len(text.split())),
                    "section_title": None,
                    "page_number": None,
                }
            )
            chunk_index += 1

        # Advance by (target - overlap) to create sliding window.
        step = max(1, target_words - overlap_words)
        start += step

    return chunks

