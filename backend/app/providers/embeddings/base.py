from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddingVector:
    values: list[float]
    model: str
    dimensions: int


class EmbeddingProvider(ABC):
    """Abstraction for text embedding backends."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Identifier for the embedding model."""

    @abstractmethod
    def embed(self, text: str) -> EmbeddingVector:
        """Embed a single text string."""

    def embed_many(self, texts: list[str]) -> list[EmbeddingVector]:
        return [self.embed(text) for text in texts]
