from pathlib import Path

import fitz

from app.services.parsing.base import TextExtractor
from app.services.parsing.exceptions import CorruptDocumentError, EmptyDocumentError


class PdfTextExtractor(TextExtractor):
    """Extract text from PDF files using PyMuPDF."""

    def extract(self, path: Path) -> str:
        try:
            with fitz.open(path) as document:
                pages = [page.get_text() for page in document]
        except Exception as exc:
            raise CorruptDocumentError(f"Failed to read PDF: {exc}") from exc

        text = "\n".join(pages).strip()
        if not text:
            raise EmptyDocumentError("PDF contains no extractable text")
        return text
