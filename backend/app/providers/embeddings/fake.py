import hashlib
import math

from app.providers.embeddings.base import EmbeddingProvider, EmbeddingVector


def _normalize(values: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in values))
    if norm == 0:
        return values
    return [v / norm for v in values]


class FakeEmbeddingProvider(EmbeddingProvider):
    """Deterministic embedding stub for unit tests."""

    def __init__(
        self,
        *,
        model_name: str = "fake-embeddings",
        dimensions: int = 8,
        profile_vectors: dict[str, list[float]] | None = None,
    ) -> None:
        self._model_name = model_name
        self._dimensions = dimensions
        self._profile_vectors = profile_vectors or {}
        self.calls: list[str] = []

    @property
    def model_name(self) -> str:
        return self._model_name

    def embed(self, text: str) -> EmbeddingVector:
        self.calls.append(text)
        if not text or not text.strip():
            return EmbeddingVector(values=[], model=self._model_name, dimensions=0)
        lowered = text.lower()
        for keyword, vector in self._profile_vectors.items():
            if keyword.lower() in lowered:
                return EmbeddingVector(
                    values=_normalize(vector),
                    model=self._model_name,
                    dimensions=len(vector),
                )
        return EmbeddingVector(
            values=_hash_to_vector(text, self._dimensions),
            model=self._model_name,
            dimensions=self._dimensions,
        )


def _hash_to_vector(text: str, dimensions: int) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values: list[float] = []
    for index in range(dimensions):
        byte = digest[index % len(digest)]
        values.append((byte / 127.5) - 1.0)
    return _normalize(values)
