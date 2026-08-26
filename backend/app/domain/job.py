from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class JobDescription(BaseModel):
    """Structured job description for matching."""

    model_config = ConfigDict(extra="forbid")

    job_id: str
    title: str
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    experience_required_years: float | None = Field(default=None, ge=0)
    education_requirements: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def title_must_be_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title must not be empty")
        return cleaned

    @field_validator("experience_required_years", mode="before")
    @classmethod
    def blank_experience_to_none(cls, value: object) -> object:
        if value is None or value == "":
            return None
        return value

    @model_validator(mode="after")
    def dedupe_preferred_skills(self) -> "JobDescription":
        required_lower = {skill.strip().lower() for skill in self.required_skills}
        self.preferred_skills = [
            skill
            for skill in self.preferred_skills
            if skill.strip() and skill.strip().lower() not in required_lower
        ]
        return self
