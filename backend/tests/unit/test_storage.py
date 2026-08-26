from pathlib import Path

import pytest

from app.providers.storage.filesystem import FilesystemStorageProvider


def test_storage_uses_uuid_not_original_filename(tmp_path: Path):
    storage = FilesystemStorageProvider(tmp_path / "uploads")
    stored = storage.save(b"%PDF-1.4 content", "../../evil.pdf", "pdf")

    assert stored.storage_path.parent == (tmp_path / "uploads").resolve()
    assert stored.storage_path.name != "evil.pdf"
    assert stored.storage_path.suffix == ".pdf"
    assert stored.original_filename == "evil.pdf"
    assert stored.storage_path.read_bytes().startswith(b"%PDF")


def test_storage_delete_only_inside_upload_dir(tmp_path: Path):
    storage = FilesystemStorageProvider(tmp_path / "uploads")
    stored = storage.save(b"%PDF-1.4 content", "resume.pdf", "pdf")
    assert stored.storage_path.exists()
    storage.delete(stored.storage_path)
    assert not stored.storage_path.exists()

    outside = tmp_path / "outside.pdf"
    outside.write_bytes(b"%PDF-1.4 content")
    from app.providers.storage.exceptions import StorageError

    with pytest.raises(StorageError) as exc:
        storage.delete(outside)
    assert exc.value.code == "PATH_TRAVERSAL"
