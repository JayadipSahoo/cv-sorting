import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.config import Settings
from app.domain.explanation import MatchExplanation
from app.domain.job import JobDescription


class MatchStore:
    """Filesystem persistence for match runs and per-candidate explanations."""

    def __init__(self, settings: Settings) -> None:
        self._root = Path(settings.upload_dir).resolve() / "matches"
        self._root.mkdir(parents=True, exist_ok=True)

    def _match_dir(self, match_id: str) -> Path:
        return self._root / match_id

    def create_match(
        self,
        *,
        job: JobDescription,
        candidate_ids: list[str],
        match_id: str | None = None,
        status: str = "completed",
    ) -> str:
        match_id = match_id or f"M{uuid.uuid4().hex[:8].upper()}"
        path = self._match_dir(match_id)
        path.mkdir(parents=True, exist_ok=True)
        payload = {
            "match_id": match_id,
            "job_id": job.job_id,
            "candidate_ids": candidate_ids,
            "status": status,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "job": job.model_dump(),
            "progress": {"completed": 0, "total": len(candidate_ids)},
        }
        (path / "match.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return match_id

    def update_match_status(
        self,
        match_id: str,
        *,
        status: str,
        completed: int | None = None,
        total: int | None = None,
    ) -> None:
        meta = self.get_match(match_id)
        if meta is None:
            return
        meta["status"] = status
        progress = meta.get("progress") or {}
        if completed is not None:
            progress["completed"] = completed
        if total is not None:
            progress["total"] = total
        meta["progress"] = progress
        if status in {"completed", "failed"}:
            meta["completed_at"] = datetime.now(timezone.utc).isoformat()
        path = self._match_dir(match_id) / "match.json"
        path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    def save_explanation(self, explanation: MatchExplanation) -> Path:
        path = self._match_dir(explanation.match_id)
        path.mkdir(parents=True, exist_ok=True)
        target = path / f"{explanation.candidate_id}.json"
        target.write_text(json.dumps(explanation.model_dump(mode="json"), indent=2), encoding="utf-8")
        return target

    def get_explanation(self, match_id: str, candidate_id: str) -> MatchExplanation | None:
        target = self._match_dir(match_id) / f"{candidate_id}.json"
        if not target.is_file():
            return None
        payload = json.loads(target.read_text(encoding="utf-8"))
        return MatchExplanation.model_validate(payload)

    def list_explanations(self, match_id: str) -> list[MatchExplanation]:
        path = self._match_dir(match_id)
        if not path.is_dir():
            return []
        results: list[MatchExplanation] = []
        for file_path in sorted(path.glob("C*.json")):
            payload = json.loads(file_path.read_text(encoding="utf-8"))
            results.append(MatchExplanation.model_validate(payload))
        return sorted(results, key=lambda item: (item.rank or 10**9, item.candidate_id))

    def get_match(self, match_id: str) -> dict | None:
        target = self._match_dir(match_id) / "match.json"
        if not target.is_file():
            return None
        return json.loads(target.read_text(encoding="utf-8"))

    def delete_match(self, match_id: str) -> bool:
        import shutil

        path = self._match_dir(match_id)
        if not path.is_dir():
            return False
        shutil.rmtree(path)
        return True
