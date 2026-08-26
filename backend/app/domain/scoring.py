from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.domain.evaluation import Recommendation


class ScoringComponent(str, Enum):
    REQUIRED_SKILLS = "required_skills"
    EXPERIENCE = "experience"
    PROJECTS = "projects"
    EDUCATION = "education"
    PREFERRED_SKILLS = "preferred_skills"
    SEMANTIC_SIMILARITY = "semantic_similarity"


class ComponentScore(BaseModel):
    """One weighted score component. overall = sum(weighted_score)."""

    model_config = ConfigDict(extra="forbid")

    component: ScoringComponent
    raw_score: int | None = Field(default=None, ge=0, le=100)
    weight: float = Field(ge=0.0, le=1.0)
    weighted_score: float = 0.0
    included: bool = True
    missing_reason: str | None = None

    @property
    def is_missing(self) -> bool:
        return self.raw_score is None


class CandidateScore(BaseModel):
    """Deterministic hybrid score for one candidate against one job."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    job_id: str
    overall_score: int = Field(ge=0, le=100)
    component_scores: list[ComponentScore] = Field(default_factory=list)
    recommendation: Recommendation
    rank: int | None = None
    weights_version: str = "default"
