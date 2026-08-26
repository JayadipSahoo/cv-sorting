from pathlib import Path

from docx import Document
from docx.opc.exceptions import PackageNotFoundError

from app.services.parsing.base import TextExtractor
from app.services.parsing.exceptions import CorruptDocumentError, EmptyDocumentError


class DocxTextExtractor(TextExtractor):
    """Extract text from DOCX files using python-docx."""

    def extract(self, path: Path) -> str:
        try:
            document = Document(path)
        except (PackageNotFoundError, ValueError, OSError) as exc:
            raise CorruptDocumentError(f"Failed to read DOCX: {exc}") from exc
        except Exception as exc:
            raise CorruptDocumentError(f"Failed to read DOCX: {exc}") from exc

        parts: list[str] = []
        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                parts.append(paragraph.text)

        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text)

        text = "\n".join(parts).strip()
        if not text:
            raise EmptyDocumentError("DOCX contains no extractable text")
        return text
