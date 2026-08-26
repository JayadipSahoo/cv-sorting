from pathlib import Path

import pytest

from app.config import Settings, get_settings
from tests.fixtures.builders import write_sample_docx, write_sample_pdf


def test_upload_pdf_returns_201(client, tmp_path: Path):
    pdf_path = write_sample_pdf(tmp_path / "resume.pdf")

    response = client.post(
        "/api/v1/resumes/upload",
        files=[("files", ("resume.pdf", pdf_path.read_bytes(), "application/pdf"))],
    )

    assert response.status_code == 201
    payload = response.json()
    assert len(payload["candidates"]) == 1
    candidate = payload["candidates"][0]
    assert candidate["status"] == "uploaded"
    assert candidate["filename"] == "resume.pdf"
    assert candidate["candidate_id"].startswith("C")
    assert candidate["extraction_status"] == "extracted"


def test_upload_docx_returns_201(client, tmp_path: Path):
    docx_path = write_sample_docx(tmp_path / "resume.docx")

    response = client.post(
        "/api/v1/resumes/upload",
        files=[
            (
                "files",
                (
                    "resume.docx",
                    docx_path.read_bytes(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            )
        ],
    )

    assert response.status_code == 201
    assert response.json()["candidates"][0]["status"] == "uploaded"


def test_upload_multiple_files(client, tmp_path: Path):
    pdf_path = write_sample_pdf(tmp_path / "a.pdf")
    docx_path = write_sample_docx(tmp_path / "b.docx")

    response = client.post(
        "/api/v1/resumes/upload",
        files=[
            ("files", ("a.pdf", pdf_path.read_bytes(), "application/pdf")),
            (
                "files",
                (
                    "b.docx",
                    docx_path.read_bytes(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            ),
        ],
    )

    assert response.status_code == 201
    assert len(response.json()["candidates"]) == 2


def test_upload_rejects_unsupported_type(client):
    response = client.post(
        "/api/v1/resumes/upload",
        files=[("files", ("notes.txt", b"hello world", "text/plain"))],
    )

    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "UNSUPPORTED_FILE_TYPE"
    assert "detail" in body


def test_upload_rejects_oversized_file(client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "1")
    get_settings.cache_clear()

    # Recreate client with new settings
    from fastapi.testclient import TestClient

    from app.db.session import reset_db_state
    from app.main import create_app

    reset_db_state()
    settings = get_settings()
    oversized = b"%PDF" + (b"x" * (settings.max_upload_size_bytes + 10))

    with TestClient(create_app()) as local_client:
        response = local_client.post(
            "/api/v1/resumes/upload",
            files=[("files", ("huge.pdf", oversized, "application/pdf"))],
        )

    assert response.status_code == 413
    assert response.json()["code"] == "FILE_TOO_LARGE"


def test_upload_rejects_empty_file(client):
    response = client.post(
        "/api/v1/resumes/upload",
        files=[("files", ("empty.pdf", b"", "application/pdf"))],
    )

    assert response.status_code == 400
    assert response.json()["code"] == "EMPTY_FILE"
