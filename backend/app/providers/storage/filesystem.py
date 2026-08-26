import re
import uuid
from pathlib import Path

from app.providers.storage.base import StoredFile, StorageProvider
from app.providers.storage.exceptions import StorageError

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Return a display-safe basename; never use as a filesystem path."""
    name = Path(filename).name
    name = name.replace("\\", "/").split("/")[-1]
    cleaned = _SAFE_FILENAME_RE.sub("_", name).strip("._")
    return cleaned or "upload"


def _is_within_directory(path: Path, directory: Path) -> bool:
    try:
        path.resolve().relative_to(directory.resolve())
        return True
    except ValueError:
        return False


class FilesystemStorageProvider(StorageProvider):
    """Store uploads under a server-controlled directory with UUID filenames."""

    def __init__(self, upload_dir: Path) -> None:
        self._upload_dir = upload_dir.resolve()
        self._upload_dir.mkdir(parents=True, exist_ok=True)

    def save(self, content: bytes, original_filename: str, extension: str) -> StoredFile:
        if not content:
            raise StorageError("Cannot store empty file", code="EMPTY_FILE")

        safe_name = sanitize_filename(original_filename)
        stored_name = f"{uuid.uuid4().hex}.{extension.lower()}"
        destination = (self._upload_dir / stored_name).resolve()

        if not _is_within_directory(destination, self._upload_dir):
            raise StorageError("Invalid storage path", code="PATH_TRAVERSAL")

        try:
            destination.write_bytes(content)
        except OSError as exc:
            raise StorageError(f"Failed to write upload: {exc}") from exc

        return StoredFile(
            storage_path=destination,
            original_filename=safe_name,
            size_bytes=len(content),
            extension=extension.lower(),
        )

    def delete(self, storage_path: Path) -> None:
        path = storage_path.resolve()
        if not _is_within_directory(path, self._upload_dir):
            raise StorageError(
                "Refusing to delete path outside upload dir",
                code="PATH_TRAVERSAL",
            )
        if path.exists() and path.is_file():
            path.unlink()
