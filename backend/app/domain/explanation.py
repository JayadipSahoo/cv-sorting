from pydantic import BaseModel, ConfigDict, Field

from app.domain.evaluation import Recommendation, RequirementScore
from app.domain.scoring import ComponentScore


class MatchExplanation(BaseModel):
    """Recruiter-facing explanation for one candidate against one job/match."""

    model_config = ConfigDict(extra="forbid")

    match_id: str
    candidate_id: str
    job_id: str
    overall_score: int = Field(ge=0, le=100)
    component_scores: list[ComponentScore] = Field(default_factory=list)
    requirement_scores: list[RequirementScore] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    recommendation: Recommendation
    rank: int | None = None
    quality_notes: list[str] = Field(default_factory=list)
