from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.evaluation import Recommendation


class LLMRequirementScore(BaseModel):
    model_config = ConfigDict(extra="ignore")

    requirement: str
    score: int | None = Field(default=None, ge=0, le=100)
    evidence: str | None = None
    missing_data: bool = False
    missing_reason: str | None = None

    @field_validator("requirement")
    @classmethod
    def requirement_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("requirement must not be empty")
        return cleaned

    @field_validator("evidence", "missing_reason", mode="before")
    @classmethod
    def blank_to_none(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def validate_missing_data_rules(self) -> "LLMRequirementScore":
        if self.missing_data:
            if self.evidence is not None:
                raise ValueError("missing_data entries must not include evidence")
            if not self.missing_reason:
                raise ValueError("missing_data entries must include missing_reason")
            return self
        if self.score is not None and self.score > 0 and not self.evidence:
            raise ValueError("positive scores require evidence unless missing_data is true")
        return self


class LLMCandidateEvaluationResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    requirement_scores: list[LLMRequirementScore] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    recommendation: Recommendation | None = None

    @field_validator("strengths", "gaps", "requirement_scores", mode="before")
    @classmethod
    def null_list_to_empty(cls, value: object) -> object:
        return [] if value is None else value
