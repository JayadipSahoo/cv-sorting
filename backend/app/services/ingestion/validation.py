from pathlib import Path

from app.config import Settings
from app.providers.storage.exceptions import FileValidationError

# Common MIME types for allowed resume formats
ALLOWED_MIME_TYPES: dict[str, set[str]] = {
    "pdf": {
        "application/pdf",
        "application/x-pdf",
    },
    "docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",  # DOCX is a ZIP; some clients report this
        "application/octet-stream",
    },
}


def detect_extension(filename: str) -> str:
    return Path(filename).suffix.lstrip(".").lower()


def validate_upload(
    *,
    filename: str | None,
    content: bytes,
    content_type: str | None,
    settings: Settings,
) -> str:
    """Validate an uploaded resume and return its normalized extension.

    Raises FileValidationError on failure.
    """
    if not filename or not filename.strip():
        raise FileValidationError("Filename is required", code="MISSING_FILENAME")

    if not content:
        raise FileValidationError("Uploaded file is empty", code="EMPTY_FILE")

    if len(content) > settings.max_upload_size_bytes:
        raise FileValidationError(
            f"File exceeds maximum size of {settings.max_upload_size_mb} MB",
            code="FILE_TOO_LARGE",
            status_code=413,
        )

    extension = detect_extension(filename)
    if extension not in settings.allowed_extensions_list:
        raise FileValidationError(
            f"Unsupported file type '.{extension}'. Allowed: {', '.join(settings.allowed_extensions_list)}",
            code="UNSUPPORTED_FILE_TYPE",
        )

    if content_type:
        mime = content_type.split(";")[0].strip().lower()
        allowed_mimes = ALLOWED_MIME_TYPES.get(extension, set())
        # Allow empty/unknown MIME from some clients; reject clearly wrong types
        if mime and allowed_mimes and mime not in allowed_mimes and mime != "application/octet-stream":
            # For PDF, reject if clearly text/html etc.
            if extension == "pdf" and mime not in allowed_mimes:
                if mime.startswith("text/") or mime in {"image/png", "image/jpeg"}:
                    raise FileValidationError(
                        f"MIME type '{mime}' does not match extension '.{extension}'",
                        code="MIME_MISMATCH",
                    )
            if extension == "docx" and mime.startswith("text/"):
                raise FileValidationError(
                    f"MIME type '{mime}' does not match extension '.{extension}'",
                    code="MIME_MISMATCH",
                )

    # Magic-byte checks for obvious mismatches
    if extension == "pdf" and not content.startswith(b"%PDF"):
        raise FileValidationError(
            "File content is not a valid PDF",
            code="INVALID_PDF_CONTENT",
        )

    if extension == "docx" and not content.startswith(b"PK"):
        raise FileValidationError(
            "File content is not a valid DOCX (ZIP) archive",
            code="INVALID_DOCX_CONTENT",
        )

    return extension
