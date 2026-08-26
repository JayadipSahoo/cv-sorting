from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Recommendation(str, Enum):
    STRONG_MATCH = "Strong Match"
    MODERATE_MATCH = "Moderate Match"
    WEAK_MATCH = "Weak Match"
    POOR_MATCH = "Poor Match"


class RequirementScoreSource(str, Enum):
    RULE = "rule"
    EMBEDDING = "embedding"
    LLM = "llm"


class RequirementScore(BaseModel):
    """Score for a single job requirement with supporting evidence."""

    model_config = ConfigDict(extra="forbid")

    requirement: str
    score: int | None = Field(default=None, ge=0, le=100)
    evidence: str | None = None
    source: RequirementScoreSource = RequirementScoreSource.LLM
    missing_data: bool = False
    missing_reason: str | None = None

    @field_validator("requirement")
    @classmethod
    def requirement_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("requirement must not be empty")
        return cleaned


class CandidateEvaluation(BaseModel):
    """LLM requirement-level evaluation for one candidate against one job."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    job_id: str
    requirement_scores: list[RequirementScore] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    recommendation: Recommendation | None = None
