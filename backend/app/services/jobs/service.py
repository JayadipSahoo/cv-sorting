import json
import logging
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.config import Settings
from app.domain.job import JobDescription
from app.providers.storage.exceptions import FileValidationError
from app.services.extraction.job_extractor import JobStructuredExtractor
from app.services.ingestion.validation import validate_upload
from app.services.parsing.exceptions import ExtractionError
from app.services.parsing.service import TextExtractionService

logger = logging.getLogger(__name__)


@dataclass
class CreatedJob:
    job_id: str
    title: str
    status: str
    structured_status: str | None = None
    job: JobDescription | None = None
    error: str | None = None
    error_code: str | None = None


class JobService:
    """Create jobs from text or uploaded documents."""

    def __init__(
        self,
        settings: Settings,
        extractor: TextExtractionService | None = None,
        structured_extractor: JobStructuredExtractor | None = None,
    ) -> None:
        self._settings = settings
        self._text_extractor = extractor or TextExtractionService()
        self._structured_extractor = structured_extractor

    def _get_structured_extractor(self) -> JobStructuredExtractor:
        if self._structured_extractor is None:
            self._structured_extractor = JobStructuredExtractor(self._settings)
        return self._structured_extractor

    def _jobs_dir(self) -> Path:
        path = Path(self._settings.upload_dir) / "jobs"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def create_from_text(self, *, title: str | None, text: str) -> CreatedJob:
        if not text or not text.strip():
            raise FileValidationError(
                "Job description text is required",
                code="EMPTY_TEXT",
            )

        job_id = self._next_job_id()
        structured = self._get_structured_extractor().extract(
            job_id=job_id,
            raw_text=text,
            title=title,
        )

        status = "created"
        if structured.status == "partial":
            status = "partially_structured"
        elif structured.status == "failed":
            status = "structure_failed"

        self._persist_job(
            structured.job,
            raw_text=text,
            structured_status=structured.status,
            error=structured.error,
            error_code=structured.error_code,
        )

        return CreatedJob(
            job_id=job_id,
            title=structured.job.title if structured.job else (title or "Untitled Job"),
            status=status,
            structured_status=structured.status,
            job=structured.job,
            error=structured.error,
            error_code=structured.error_code,
        )

    def create_from_upload(
        self,
        *,
        title: str | None,
        filename: str,
        content: bytes,
        content_type: str | None = None,
    ) -> CreatedJob:
        extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        allowed = set(self._settings.allowed_extensions_list) | {"txt"}

        if extension not in allowed:
            raise FileValidationError(
                f"Unsupported file type '.{extension}'. Allowed: {', '.join(sorted(allowed))}",
                code="UNSUPPORTED_FILE_TYPE",
            )

        if not content:
            raise FileValidationError("Uploaded file is empty", code="EMPTY_FILE")

        if len(content) > self._settings.max_upload_size_bytes:
            raise FileValidationError(
                f"File exceeds maximum size of {self._settings.max_upload_size_mb} MB",
                code="FILE_TOO_LARGE",
                status_code=413,
            )

        if extension == "txt":
            text = content.decode("utf-8", errors="replace")
        else:
            jobs_dir = self._jobs_dir()
            temp_path = jobs_dir / f"upload_{uuid.uuid4().hex}.{extension}"
            temp_path.write_bytes(content)
            try:
                if extension in {"pdf", "docx"}:
                    # Reuse upload validation magic-byte checks for binary formats
                    validate_upload(
                        filename=filename,
                        content=content,
                        content_type=content_type,
                        settings=self._settings,
                    )
                text = self._text_extractor.extract(temp_path)
            except ExtractionError as exc:
                raise FileValidationError(exc.message, code=exc.code) from exc
            finally:
                if temp_path.exists():
                    temp_path.unlink()

        return self.create_from_text(title=title, text=text)

    def _next_job_id(self) -> str:
        return f"JOB{uuid.uuid4().hex[:8].upper()}"

    def _persist_job(
        self,
        job: JobDescription | None,
        *,
        raw_text: str,
        structured_status: str,
        error: str | None,
        error_code: str | None,
    ) -> None:
        if job is None:
            return
        payload = {
            "job": job.model_dump(),
            "raw_text": raw_text,
            "structured_status": structured_status,
            "error": error,
            "error_code": error_code,
        }
        path = self._jobs_dir() / f"{job.job_id}.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def get(self, job_id: str) -> JobDescription | None:
        path = self._jobs_dir() / f"{job_id}.json"
        if not path.is_file():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        job_data = payload.get("job")
        if not job_data:
            return None
        return JobDescription.model_validate(job_data)

    def delete(self, job_id: str) -> bool:
        path = self._jobs_dir() / f"{job_id}.json"
        if not path.is_file():
            return False
        path.unlink()
        return True
