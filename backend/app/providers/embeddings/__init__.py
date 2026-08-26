from app.config import Settings
from app.providers.embeddings.base import EmbeddingProvider, EmbeddingVector
from app.providers.embeddings.exceptions import EmbeddingError, EmbeddingUnavailableError
from app.providers.embeddings.fake import FakeEmbeddingProvider
from app.providers.embeddings.llamaindex import LlamaIndexEmbeddingProvider

_DEFAULT_FAKE_PROFILES = {
    "backend": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    "java": [0.9, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    "kafka": [0.85, 0.15, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    "spring": [0.88, 0.12, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    "frontend": [0.0, 0.0, 1.0, 0.2, 0.0, 0.0, 0.0, 0.0],
    "react": [0.0, 0.0, 0.95, 0.25, 0.0, 0.0, 0.0, 0.0],
    "marketing": [0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    "photoshop": [0.0, 0.95, 0.05, 0.0, 0.0, 0.0, 0.0, 0.0],
}


def create_embedding_provider(settings: Settings) -> EmbeddingProvider:
    """LlamaIndex for semantic matching; fake for offline tests."""
    if settings.embedding_backend == "fake":
        return FakeEmbeddingProvider(
            model_name="fake-embeddings",
            profile_vectors=dict(_DEFAULT_FAKE_PROFILES),
        )
    return LlamaIndexEmbeddingProvider(settings)


__all__ = [
    "EmbeddingError",
    "EmbeddingProvider",
    "EmbeddingUnavailableError",
    "EmbeddingVector",
    "FakeEmbeddingProvider",
    "LlamaIndexEmbeddingProvider",
    "create_embedding_provider",
]
