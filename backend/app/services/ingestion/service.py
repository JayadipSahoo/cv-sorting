import json
import logging
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.config import Settings
from app.domain.resume import Resume
from app.providers.storage.base import StorageProvider, StoredFile
from app.providers.storage.filesystem import FilesystemStorageProvider
from app.services.extraction.resume_extractor import ResumeStructuredExtractor
from app.services.ingestion.validation import validate_upload
from app.services.parsing.exceptions import ExtractionError
from app.services.parsing.open_resume import OpenResumeParser
from app.services.parsing.service import TextExtractionService

logger = logging.getLogger(__name__)


@dataclass
class IngestedResume:
    candidate_id: str
    filename: str
    status: str
    storage_path: str
    size_bytes: int
    extracted_text: str | None = None
    extraction_status: str = "pending"
    structured_status: str | None = None
    resume: Resume | None = None
    error: str | None = None
    error_code: str | None = None


class ResumeIngestionService:
    """Validate, store, extract text, and optionally structure resumes."""

    def __init__(
        self,
        settings: Settings,
        storage: StorageProvider | None = None,
        extractor: TextExtractionService | None = None,
        structured_extractor: ResumeStructuredExtractor | None = None,
        open_resume: OpenResumeParser | None = None,
    ) -> None:
        self._settings = settings
        self._storage = storage or FilesystemStorageProvider(Path(settings.upload_dir))
        self._extractor = extractor or TextExtractionService()
        self._open_resume = open_resume or OpenResumeParser(self._extractor)
        self._structured_extractor = structured_extractor

    def _get_structured_extractor(self) -> ResumeStructuredExtractor:
        if self._structured_extractor is None:
            self._structured_extractor = ResumeStructuredExtractor(self._settings)
        return self._structured_extractor

    def ingest(
        self,
        *,
        filename: str,
        content: bytes,
        content_type: str | None = None,
    ) -> IngestedResume:
        extension = validate_upload(
            filename=filename,
            content=content,
            content_type=content_type,
            settings=self._settings,
        )

        candidate_id = self._next_candidate_id()
        stored = self._storage.save(content, filename, extension)

        try:
            text = self._open_resume.extract_text(stored.storage_path)
        except ExtractionError as exc:
            logger.warning(
                "Text extraction failed",
                extra={
                    "extra_fields": {
                        "candidate_id": candidate_id,
                        "code": exc.code,
                        "extension": extension,
                    }
                },
            )
            self._write_metadata(
                stored,
                candidate_id=candidate_id,
                extraction_status="failed",
                structured_status=None,
                error=exc.message,
                error_code=exc.code,
                extracted_text=None,
                resume=None,
            )
            return IngestedResume(
                candidate_id=candidate_id,
                filename=stored.original_filename,
                status="extraction_failed",
                storage_path=str(stored.storage_path),
                size_bytes=stored.size_bytes,
                extracted_text=None,
                extraction_status="failed",
                error=exc.message,
                error_code=exc.code,
            )

        structured = self._get_structured_extractor().extract(
            candidate_id=candidate_id,
            raw_text=text,
        )

        status = "uploaded"
        if structured.status == "partial":
            status = "partially_structured"
        elif structured.status == "failed":
            status = "structure_failed"

        self._write_metadata(
            stored,
            candidate_id=candidate_id,
            extraction_status="extracted",
            structured_status=structured.status,
            error=structured.error,
            error_code=structured.error_code,
            extracted_text=text,
            resume=structured.resume,
        )

        return IngestedResume(
            candidate_id=candidate_id,
            filename=stored.original_filename,
            status=status,
            storage_path=str(stored.storage_path),
            size_bytes=stored.size_bytes,
            extracted_text=text,
            extraction_status="extracted",
            structured_status=structured.status,
            resume=structured.resume,
            error=structured.error,
            error_code=structured.error_code,
        )

    def _next_candidate_id(self) -> str:
        return f"C{uuid.uuid4().hex[:8].upper()}"

    def _write_metadata(
        self,
        stored: StoredFile,
        *,
        candidate_id: str,
        extraction_status: str,
        structured_status: str | None,
        error: str | None,
        error_code: str | None,
        extracted_text: str | None,
        resume: Resume | None,
    ) -> None:
        meta_path = stored.storage_path.with_suffix(stored.storage_path.suffix + ".meta.json")
        persist_text = self._settings.persist_extracted_text
        payload = {
            "candidate_id": candidate_id,
            "original_filename": stored.original_filename,
            "storage_path": str(stored.storage_path),
            "size_bytes": stored.size_bytes,
            "extension": stored.extension,
            "extraction_status": extraction_status,
            "structured_status": structured_status,
            "error": error,
            "error_code": error_code,
            "extracted_text_chars": len(extracted_text) if extracted_text else 0,
            "extracted_text": extracted_text if persist_text else None,
            "resume": resume.model_dump() if resume else None,
        }
        meta_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
