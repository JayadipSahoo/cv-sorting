import os

import pytest

from app.config import Settings, get_settings
from app.db.session import reset_db_state


@pytest.fixture(autouse=True)
def reset_settings_cache():
    get_settings.cache_clear()
    reset_db_state()
    yield
    get_settings.cache_clear()
    reset_db_state()


@pytest.fixture
def test_settings(monkeypatch: pytest.MonkeyPatch, tmp_path) -> Settings:
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("APP_VERSION", "0.1.0-test")
    monkeypatch.setenv("EXTRACTION_USE_LLM", "false")
    monkeypatch.setenv("MATCH_USE_LLM", "false")
    monkeypatch.setenv("EMBEDDING_BACKEND", "fake")
    monkeypatch.setenv("LLM_MAX_RETRIES", "2")
    get_settings.cache_clear()
    reset_db_state()
    return get_settings()


@pytest.fixture
def client(test_settings: Settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client
