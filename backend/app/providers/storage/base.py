from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StoredFile:
    storage_path: Path
    original_filename: str
    size_bytes: int
    extension: str


class StorageProvider(ABC):
    """Abstraction for persisting uploaded documents."""

    @abstractmethod
    def save(self, content: bytes, original_filename: str, extension: str) -> StoredFile:
        """Persist file bytes and return metadata. Never uses the original filename as a path."""

    @abstractmethod
    def delete(self, storage_path: Path) -> None:
        """Remove a previously stored file if it exists."""
