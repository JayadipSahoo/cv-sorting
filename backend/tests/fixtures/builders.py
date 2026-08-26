"""Helpers to generate PDF/DOCX fixtures for tests."""

from pathlib import Path

import fitz
from docx import Document


SAMPLE_RESUME_TEXT = (
    "Jane Doe\n"
    "Email: jane.doe@example.com\n"
    "Skills: Java, Spring Boot, Kafka\n"
    "Experience: Senior Backend Engineer at Acme Corp for 4 years.\n"
    "Built event-driven microservices using Java and Kafka.\n"
)


def write_sample_pdf(path: Path, text: str = SAMPLE_RESUME_TEXT) -> Path:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    document.save(path)
    document.close()
    return path


def write_sample_docx(path: Path, text: str = SAMPLE_RESUME_TEXT) -> Path:
    document = Document()
    for line in text.split("\n"):
        document.add_paragraph(line)
    document.save(path)
    return path


def write_empty_pdf(path: Path) -> Path:
    document = fitz.open()
    document.new_page()
    document.save(path)
    document.close()
    return path


def write_corrupt_pdf(path: Path) -> Path:
    path.write_bytes(b"%PDF-1.4\nnot a real pdf body")
    return path


def write_corrupt_docx(path: Path) -> Path:
    # Valid ZIP magic but not a DOCX package
    path.write_bytes(b"PK\x03\x04corrupt-docx-content")
    return path


def write_image_only_pdf(path: Path) -> Path:
    """PDF with drawn content but no extractable text (scanned/image-like)."""
    document = fitz.open()
    page = document.new_page()
    # Vector graphics only — page.get_text() should be empty
    page.draw_rect(page.rect, color=(0.2, 0.2, 0.2), fill=(0.85, 0.85, 0.85), width=2)
    page.draw_circle(fitz.Point(300, 400), 40, color=(0.1, 0.1, 0.1), fill=(0.7, 0.7, 0.7))
    document.save(path)
    document.close()
    return path


def write_two_column_pdf(path: Path) -> Path:
    """Simple two-column layout with distinct phrases in each column."""
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 100), "LEFTCOL Java Kafka")
    page.insert_text((320, 100), "RIGHTCOL Spring Boot Docker")
    document.save(path)
    document.close()
    return path


def write_long_text_pdf(path: Path, *, chars: int = 60000) -> Path:
    chunk = "LongResumeToken "
    text = (chunk * ((chars // len(chunk)) + 1))[:chars]
    return write_sample_pdf(path, text)
