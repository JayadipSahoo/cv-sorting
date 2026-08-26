from pathlib import Path

import pytest

from app.config import Settings
from app.providers.storage.exceptions import FileValidationError
from app.services.ingestion.validation import validate_upload


def test_validate_rejects_empty_file(test_settings: Settings):
    with pytest.raises(FileValidationError) as exc_info:
        validate_upload(
            filename="resume.pdf",
            content=b"",
            content_type="application/pdf",
            settings=test_settings,
        )
    assert exc_info.value.code == "EMPTY_FILE"


def test_validate_rejects_unsupported_extension(test_settings: Settings):
    with pytest.raises(FileValidationError) as exc_info:
        validate_upload(
            filename="resume.txt",
            content=b"hello",
            content_type="text/plain",
            settings=test_settings,
        )
    assert exc_info.value.code == "UNSUPPORTED_FILE_TYPE"


def test_validate_rejects_oversized_file(test_settings: Settings, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "1")
    from app.config import get_settings

    get_settings.cache_clear()
    settings = get_settings()

    content = b"%PDF" + (b"x" * (settings.max_upload_size_bytes + 1))
    with pytest.raises(FileValidationError) as exc_info:
        validate_upload(
            filename="huge.pdf",
            content=content,
            content_type="application/pdf",
            settings=settings,
        )
    assert exc_info.value.code == "FILE_TOO_LARGE"
    assert exc_info.value.status_code == 413


def test_validate_rejects_non_pdf_content(test_settings: Settings):
    with pytest.raises(FileValidationError) as exc_info:
        validate_upload(
            filename="fake.pdf",
            content=b"not a pdf",
            content_type="application/pdf",
            settings=test_settings,
        )
    assert exc_info.value.code == "INVALID_PDF_CONTENT"


def test_validate_rejects_non_docx_content(test_settings: Settings):
    with pytest.raises(FileValidationError) as exc_info:
        validate_upload(
            filename="fake.docx",
            content=b"not a zip",
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            settings=test_settings,
        )
    assert exc_info.value.code == "INVALID_DOCX_CONTENT"


def test_validate_accepts_valid_pdf_header(test_settings: Settings):
    extension = validate_upload(
        filename="resume.pdf",
        content=b"%PDF-1.4 fake but header ok for validation stage",
        content_type="application/pdf",
        settings=test_settings,
    )
    assert extension == "pdf"


def test_sanitize_path_traversal_filename():
    from app.providers.storage.filesystem import sanitize_filename

    assert sanitize_filename("../../etc/passwd.pdf") == "passwd.pdf"
    assert sanitize_filename("C:\\Users\\evil\\resume.docx") == "resume.docx"
