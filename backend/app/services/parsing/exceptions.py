"""Text extraction errors with stable error codes."""


class ExtractionError(Exception):
    """Base error for document text extraction failures."""

    def __init__(self, message: str, code: str = "EXTRACTION_FAILED") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class UnsupportedFileTypeError(ExtractionError):
    def __init__(self, message: str = "Unsupported file type") -> None:
        super().__init__(message, code="UNSUPPORTED_FILE_TYPE")


class EmptyDocumentError(ExtractionError):
    def __init__(self, message: str = "Document contains no extractable text") -> None:
        super().__init__(message, code="EMPTY_DOCUMENT")


class CorruptDocumentError(ExtractionError):
    def __init__(self, message: str = "Document is corrupt or unreadable") -> None:
        super().__init__(message, code="CORRUPT_DOCUMENT")
