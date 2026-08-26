import hashlib
import json
from pathlib import Path

from app.providers.embeddings.base import EmbeddingProvider, EmbeddingVector


class EmbeddingCache:
    """Filesystem cache for embedding vectors keyed by model and text hash."""

    def __init__(self, cache_dir: Path) -> None:
        self._cache_dir = cache_dir.resolve()
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    def _key(self, model_name: str, text: str) -> str:
        digest = hashlib.sha256(f"{model_name}:{text}".encode("utf-8")).hexdigest()
        return digest

    def _path_for(self, key: str) -> Path:
        return self._cache_dir / f"{key}.json"

    def get(self, model_name: str, text: str) -> EmbeddingVector | None:
        path = self._path_for(self._key(model_name, text))
        if not path.is_file():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        return EmbeddingVector(
            values=[float(v) for v in payload["values"]],
            model=payload["model"],
            dimensions=int(payload["dimensions"]),
        )

    def set(self, model_name: str, text: str, vector: EmbeddingVector) -> None:
        path = self._path_for(self._key(model_name, text))
        payload = {
            "values": vector.values,
            "model": vector.model,
            "dimensions": vector.dimensions,
        }
        path.write_text(json.dumps(payload), encoding="utf-8")
