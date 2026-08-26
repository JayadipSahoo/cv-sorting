import logging
import sys
from typing import Any

from app.config import Settings

_PII_FIELD_NAMES = frozenset(
    {
        "email",
        "phone",
        "raw_text",
        "extracted_text",
        "resume_text",
        "job_text",
        "content",
        "body",
    }
)


def redact_log_fields(fields: dict[str, Any]) -> dict[str, Any]:
    """Drop or mask fields that commonly contain PII or raw document text."""
    safe: dict[str, Any] = {}
    for key, value in fields.items():
        lowered = key.lower()
        if (
            lowered in _PII_FIELD_NAMES
            or lowered.endswith("_email")
            or lowered.endswith("_phone")
        ):
            safe[key] = "[redacted]"
            continue
        if isinstance(value, str) and "@" in value and " " not in value.strip():
            safe[key] = "[redacted]"
            continue
        safe[key] = value
    return safe


class StructuredFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        parts: list[str] = [
            f"timestamp={self.formatTime(record, self.datefmt)}",
            f"level={record.levelname}",
            f"logger={record.name}",
            f"message={record.getMessage()}",
        ]
        extra_fields = redact_log_fields(getattr(record, "extra_fields", {}) or {})
        for key, value in extra_fields.items():
            parts.append(f"{key}={value}")
        if record.exc_info:
            parts.append(f"exception={self.formatException(record.exc_info)}")
        return " ".join(parts)


def setup_logging(settings: Settings) -> None:
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(settings.log_level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(StructuredFormatter())
    root.addHandler(handler)

    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def log_extra(logger: logging.Logger, level: int, message: str, **fields: Any) -> None:
    record = logger.makeRecord(
        logger.name,
        level,
        "(unknown file)",
        0,
        message,
        (),
        None,
    )
    record.extra_fields = redact_log_fields(fields)
    logger.handle(record)
