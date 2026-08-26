from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from app.domain.job import JobDescription
from app.domain.resume import Resume


class LabeledCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resume: Resume
    relevance: int = Field(ge=0, le=3)
    llm_stub_response: dict | None = None


class EvaluationQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job: JobDescription
    candidates: list[LabeledCandidate]


class EvaluationDataset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: str
    version: str
    description: str = ""
    relevance_scale: dict[str, str] = Field(default_factory=dict)
    default_relevance_threshold: int = 2
    queries: list[EvaluationQuery]

    def graded_relevance(self, job_id: str) -> dict[str, float]:
        for query in self.queries:
            if query.job.job_id == job_id:
                return {
                    item.resume.candidate_id: float(item.relevance)
                    for item in query.candidates
                }
        raise KeyError(f"Unknown job_id: {job_id}")


def load_evaluation_dataset(path: Path | str) -> EvaluationDataset:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return EvaluationDataset.model_validate(payload)


def default_dataset_path() -> Path:
    """Resolve data/evaluation/dataset_v1.json from common working directories."""
    candidates = [
        Path("data/evaluation/dataset_v1.json"),
        Path("../data/evaluation/dataset_v1.json"),
        Path(__file__).resolve().parents[3] / "data" / "evaluation" / "dataset_v1.json",
    ]
    for path in candidates:
        if path.is_file():
            return path.resolve()
    raise FileNotFoundError(
        "Could not find data/evaluation/dataset_v1.json; pass --dataset explicitly"
    )
