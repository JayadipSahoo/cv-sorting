class EmbeddingError(Exception):
    def __init__(self, message: str, code: str = "EMBEDDING_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class EmbeddingUnavailableError(EmbeddingError):
    def __init__(self, message: str = "Embedding provider unavailable") -> None:
        super().__init__(message, code="EMBEDDING_UNAVAILABLE")
