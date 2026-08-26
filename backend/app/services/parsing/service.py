from pathlib import Path

from app.services.parsing.base import TextExtractor
from app.services.parsing.docx_extractor import DocxTextExtractor
from app.services.parsing.exceptions import UnsupportedFileTypeError
from app.services.parsing.pdf_extractor import PdfTextExtractor


class TextExtractionService:
    """Selects an extractor by file extension and returns plain text."""

    def __init__(
        self,
        extractors: dict[str, TextExtractor] | None = None,
    ) -> None:
        self._extractors = extractors or {
            "pdf": PdfTextExtractor(),
            "docx": DocxTextExtractor(),
        }

    def extract(self, path: Path) -> str:
        extension = path.suffix.lstrip(".").lower()
        extractor = self._extractors.get(extension)
        if extractor is None:
            raise UnsupportedFileTypeError(
                f"No text extractor registered for '.{extension}' files"
            )
        return extractor.extract(path)

    @property
    def supported_extensions(self) -> set[str]:
        return set(self._extractors.keys())
