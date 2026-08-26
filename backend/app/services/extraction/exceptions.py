"""Resume structured extraction errors."""


class StructuredExtractionError(Exception):
    def __init__(self, message: str, code: str = "STRUCTURED_EXTRACTION_FAILED") -> None:
        super().__init__(message)
        self.message = message
        self.code = code
