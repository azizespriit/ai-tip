from __future__ import annotations

from io import BytesIO
import zipfile

import pytest

from app.core.common.exceptions import ValidationAppError
from app.slices.architecture.service import ArchitectureService


DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _build_docx_like_payload() -> bytes:
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types></Types>")
        archive.writestr("word/document.xml", "<w:document></w:document>")
    return buffer.getvalue()


def _build_non_docx_zip_payload() -> bytes:
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("notes/readme.txt", "plain zip content")
    return buffer.getvalue()


def test_detect_mime_type_accepts_docx_payload() -> None:
    payload = _build_docx_like_payload()

    detected = ArchitectureService._detect_mime_type(payload)

    assert detected == DOCX_MIME


def test_detect_mime_type_rejects_non_docx_zip_payload() -> None:
    payload = _build_non_docx_zip_payload()

    with pytest.raises(ValidationAppError) as exc:
        ArchitectureService._detect_mime_type(payload)

    assert exc.value.error_code == "ARCH_UNSUPPORTED_FILE_TYPE"
