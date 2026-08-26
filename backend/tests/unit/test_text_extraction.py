from pathlib import Path

import pytest

from app.services.parsing.docx_extractor import DocxTextExtractor
from app.services.parsing.exceptions import CorruptDocumentError, EmptyDocumentError
from app.services.parsing.pdf_extractor import PdfTextExtractor
from app.services.parsing.service import TextExtractionService
from tests.fixtures.builders import (
    SAMPLE_RESUME_TEXT,
    write_corrupt_docx,
    write_corrupt_pdf,
    write_empty_pdf,
    write_sample_docx,
    write_sample_pdf,
)


def test_pdf_extraction_returns_text(tmp_path: Path):
    pdf_path = write_sample_pdf(tmp_path / "resume.pdf")
    text = PdfTextExtractor().extract(pdf_path)
    assert "Jane Doe" in text
    assert "Java" in text


def test_docx_extraction_returns_text(tmp_path: Path):
    docx_path = write_sample_docx(tmp_path / "resume.docx")
    text = DocxTextExtractor().extract(docx_path)
    assert "Jane Doe" in text
    assert "Spring Boot" in text


def test_pdf_empty_document_raises(tmp_path: Path):
    pdf_path = write_empty_pdf(tmp_path / "empty.pdf")
    with pytest.raises(EmptyDocumentError) as exc_info:
        PdfTextExtractor().extract(pdf_path)
    assert exc_info.value.code == "EMPTY_DOCUMENT"


def test_pdf_corrupt_document_raises(tmp_path: Path):
    pdf_path = write_corrupt_pdf(tmp_path / "corrupt.pdf")
    with pytest.raises(CorruptDocumentError) as exc_info:
        PdfTextExtractor().extract(pdf_path)
    assert exc_info.value.code == "CORRUPT_DOCUMENT"


def test_docx_corrupt_document_raises(tmp_path: Path):
    docx_path = write_corrupt_docx(tmp_path / "corrupt.docx")
    with pytest.raises(CorruptDocumentError) as exc_info:
        DocxTextExtractor().extract(docx_path)
    assert exc_info.value.code == "CORRUPT_DOCUMENT"


def test_extraction_service_routes_by_extension(tmp_path: Path):
    service = TextExtractionService()
    pdf_path = write_sample_pdf(tmp_path / "a.pdf")
    docx_path = write_sample_docx(tmp_path / "b.docx")

    assert "Jane Doe" in service.extract(pdf_path)
    assert "Jane Doe" in service.extract(docx_path)
    assert SAMPLE_RESUME_TEXT.split("\n")[0] in service.extract(pdf_path)


def test_extraction_service_rejects_unsupported_extension(tmp_path: Path):
    from app.services.parsing.exceptions import UnsupportedFileTypeError

    path = tmp_path / "notes.txt"
    path.write_text("hello")
    with pytest.raises(UnsupportedFileTypeError):
        TextExtractionService().extract(path)
