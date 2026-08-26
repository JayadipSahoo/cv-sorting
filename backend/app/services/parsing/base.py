from abc import ABC, abstractmethod
from pathlib import Path


class TextExtractor(ABC):
    """Abstraction for extracting plain text from a document file."""

    @abstractmethod
    def extract(self, path: Path) -> str:
        """Extract text from a file at the given path.

        Raises:
            ExtractionError: when extraction fails.
        """
