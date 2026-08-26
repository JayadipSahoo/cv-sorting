from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "cv-sorting"
    app_version: str = "0.1.0"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    environment: Literal["development", "test", "production"] = "development"

    database_url: str = Field(
        default="postgresql://cvsorting:cvsorting@localhost:5432/cvsorting",
    )

    upload_dir: str = "./data/uploads"
    max_upload_size_mb: int = 10
    allowed_extensions: str = "pdf,docx"

    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.2"
    llm_timeout_seconds: int = 120
    llm_max_retries: int = 2
    llm_temperature: float = 0.1
    # LLM calls always go through LangChain → Ollama (no direct HTTP client).

    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_device: str = "cpu"
    embedding_cache_enabled: bool = True
    # Semantic matching uses LlamaIndex (fake only for offline tests/CI).
    embedding_backend: Literal["llamaindex", "fake"] = "llamaindex"

    scoring_weight_required_skills: float = 0.35
    scoring_weight_experience: float = 0.25
    scoring_weight_projects: float = 0.15
    scoring_weight_education: float = 0.10
    scoring_weight_preferred_skills: float = 0.10
    scoring_weight_semantic: float = 0.05

    skill_aliases_path: str = "./backend/app/data/skill_aliases.json"
    extraction_use_llm: bool = True
    match_use_llm: bool = True
    prompts_dir: str = "./backend/app/prompts"
    max_extraction_chars: int = 50000
    persist_extracted_text: bool = False

    cors_origins: str = "http://localhost:5173"

    @field_validator("allowed_extensions", mode="before")
    @classmethod
    def normalize_extensions(cls, value: str | list[str]) -> str:
        if isinstance(value, list):
            return ",".join(value)
        return value

    @field_validator("embedding_backend", mode="before")
    @classmethod
    def normalize_embedding_backend(cls, value: object) -> object:
        # Migrate legacy sentence-transformers setting to LlamaIndex.
        if value == "sentence_transformers":
            return "llamaindex"
        return value

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.allowed_extensions.split(",") if ext.strip()]

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def scoring_weights(self) -> dict[str, float]:
        return {
            "required_skills": self.scoring_weight_required_skills,
            "experience": self.scoring_weight_experience,
            "projects": self.scoring_weight_projects,
            "education": self.scoring_weight_education,
            "preferred_skills": self.scoring_weight_preferred_skills,
            "semantic_similarity": self.scoring_weight_semantic,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
