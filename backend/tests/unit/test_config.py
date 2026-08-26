import os

import pytest

from app.config import Settings, get_settings


def test_settings_load_defaults(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("APP_NAME", raising=False)
    monkeypatch.delenv("APP_VERSION", raising=False)
    get_settings.cache_clear()

    settings = Settings()

    assert settings.app_name == "cv-sorting"
    assert settings.app_version == "0.1.0"
    assert settings.environment == "development"


def test_settings_load_from_environment(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_NAME", "test-app")
    monkeypatch.setenv("APP_VERSION", "9.9.9")
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("ALLOWED_EXTENSIONS", "pdf,docx,txt")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.app_name == "test-app"
    assert settings.app_version == "9.9.9"
    assert settings.environment == "test"
    assert settings.log_level == "DEBUG"
    assert settings.allowed_extensions_list == ["pdf", "docx", "txt"]
    assert settings.cors_origins_list == ["http://localhost:3000", "http://localhost:5173"]


def test_max_upload_size_bytes_computed():
    settings = Settings(max_upload_size_mb=10)
    assert settings.max_upload_size_bytes == 10 * 1024 * 1024


def test_scoring_weights_available():
    settings = Settings()
    weights = settings.scoring_weights
    assert set(weights.keys()) == {
        "required_skills",
        "experience",
        "projects",
        "education",
        "preferred_skills",
        "semantic_similarity",
    }
    assert abs(sum(weights.values()) - 1.0) < 0.001
