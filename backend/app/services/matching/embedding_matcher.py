from dataclasses import dataclass
from pathlib import Path

from app.config import Settings
from app.domain.job import JobDescription
from app.domain.resume import Resume
from app.providers.embeddings.base import EmbeddingProvider, EmbeddingVector
from app.providers.embeddings import create_embedding_provider
from app.services.matching.embedding_cache import EmbeddingCache
from app.services.matching.representations import (
    build_candidate_embedding_text,
    build_job_embedding_text,
)
from app.services.matching.similarity import cosine_similarity


@dataclass(frozen=True)
class SemanticSimilarityResult:
    similarity: float | None
    status: str
    candidate_text: str
    job_text: str
    model: str | None = None
    reason: str | None = None


class EmbeddingMatcher:
    """Compute semantic similarity between a candidate and a job description."""

    def __init__(
        self,
        settings: Settings,
        provider: EmbeddingProvider | None = None,
        cache: EmbeddingCache | None = None,
    ) -> None:
        self._settings = settings
        self._provider = provider or create_embedding_provider(settings)
        cache_dir = Path(settings.upload_dir) / "embedding_cache"
        self._cache = cache if cache is not None else EmbeddingCache(cache_dir)

    @property
    def provider(self) -> EmbeddingProvider:
        return self._provider

    def compare(self, resume: Resume, job: JobDescription) -> SemanticSimilarityResult:
        candidate_text = build_candidate_embedding_text(resume)
        job_text = build_job_embedding_text(job)

        if not candidate_text.strip():
            return SemanticSimilarityResult(
                similarity=None,
                status="missing_candidate_text",
                candidate_text=candidate_text,
                job_text=job_text,
                reason="Candidate representation is empty",
            )

        if not job_text.strip():
            return SemanticSimilarityResult(
                similarity=None,
                status="missing_job_text",
                candidate_text=candidate_text,
                job_text=job_text,
                reason="Job representation is empty",
            )

        candidate_vector = self._embed_with_cache(candidate_text)
        job_vector = self._embed_with_cache(job_text)

        if not candidate_vector.values or not job_vector.values:
            return SemanticSimilarityResult(
                similarity=None,
                status="empty_embedding",
                candidate_text=candidate_text,
                job_text=job_text,
                model=self._provider.model_name,
                reason="Embedding provider returned an empty vector",
            )

        similarity = cosine_similarity(candidate_vector.values, job_vector.values)
        return SemanticSimilarityResult(
            similarity=similarity,
            status="computed",
            candidate_text=candidate_text,
            job_text=job_text,
            model=self._provider.model_name,
        )

    def _embed_with_cache(self, text: str) -> EmbeddingVector:
        model_name = self._provider.model_name
        if self._settings.embedding_cache_enabled:
            cached = self._cache.get(model_name, text)
            if cached is not None:
                return cached
        vector = self._provider.embed(text)
        if vector.values and self._settings.embedding_cache_enabled:
            self._cache.set(model_name, text, vector)
        return vector
