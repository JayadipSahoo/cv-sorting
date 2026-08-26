import json
from pathlib import Path

from app.config import Settings
from app.domain.resume import Resume


class CandidateStore:
    """Load structured candidates from ingestion metadata files."""

    def __init__(self, settings: Settings) -> None:
        self._upload_dir = Path(settings.upload_dir).resolve()

    def get(self, candidate_id: str) -> Resume | None:
        if not self._upload_dir.is_dir():
            return None
        for meta_path in self._upload_dir.glob("*.meta.json"):
            try:
                payload = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if payload.get("candidate_id") != candidate_id:
                continue
            resume_data = payload.get("resume")
            if not resume_data:
                return None
            return Resume.model_validate(resume_data)
        return None

    def save(self, resume: Resume) -> Path:
        """Persist a structured resume for API/testing without re-upload."""
        self._upload_dir.mkdir(parents=True, exist_ok=True)
        path = self._upload_dir / f"{resume.candidate_id}.meta.json"
        payload = {
            "candidate_id": resume.candidate_id,
            "extraction_status": "extracted",
            "structured_status": "extracted",
            "resume": resume.model_dump(),
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path

    def delete(self, candidate_id: str) -> bool:
        """Remove candidate metadata and original upload files if present."""
        if not self._upload_dir.is_dir():
            return False
        deleted = False
        for meta_path in list(self._upload_dir.glob("*.meta.json")):
            try:
                payload = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if payload.get("candidate_id") != candidate_id:
                continue
            storage_path = payload.get("storage_path")
            if storage_path:
                upload = Path(storage_path).resolve()
                if upload.is_file() and upload.is_relative_to(self._upload_dir):
                    upload.unlink(missing_ok=True)
            meta_path.unlink(missing_ok=True)
            deleted = True
        return deleted
