"""LlamaIndex embedding provider (sole production semantic backend).

Uses LlamaIndex HuggingFace embeddings for candidate–job similarity.
"""

from __future__ import annotations

from app.config import Settings
from app.providers.embeddings.base import EmbeddingProvider, EmbeddingVector
from app.providers.embeddings.exceptions import EmbeddingUnavailableError


class LlamaIndexEmbeddingProvider(EmbeddingProvider):
    """Embed text via LlamaIndex's HuggingFace embedding wrapper."""

    def __init__(self, settings: Settings, embed_model: object | None = None) -> None:
        self._settings = settings
        self._embed_model = embed_model

    @property
    def model_name(self) -> str:
        return self._settings.embedding_model

    def _get_model(self) -> object:
        if self._embed_model is not None:
            return self._embed_model
        try:
            from llama_index.embeddings.huggingface import HuggingFaceEmbedding
        except ImportError as exc:
            raise EmbeddingUnavailableError(
                "llama-index embeddings are required. Install backend dependencies "
                "(pip install -e .) for LlamaIndex semantic matching."
            ) from exc

        self._embed_model = HuggingFaceEmbedding(
            model_name=self._settings.embedding_model,
            device=self._settings.embedding_device,
        )
        return self._embed_model

    def embed(self, text: str) -> EmbeddingVector:
        if not text or not text.strip():
            return EmbeddingVector(values=[], model=self.model_name, dimensions=0)
        model = self._get_model()
        try:
            vector = model.get_text_embedding(text)  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001
            raise EmbeddingUnavailableError(f"LlamaIndex embedding failed: {exc}") from exc
        values = [float(x) for x in vector]
        return EmbeddingVector(
            values=values,
            model=self.model_name,
            dimensions=len(values),
        )
