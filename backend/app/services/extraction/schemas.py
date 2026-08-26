from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.resume import Certification, Education, Experience, Project


class LLMResumeSemantics(BaseModel):
    """Semantic fields expected from the LLM. Missing data uses empty lists / nulls."""

    model_config = ConfigDict(extra="ignore")

    name: str | None = None
    skills: list[str] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)

    @field_validator("name", mode="before")
    @classmethod
    def blank_name_to_none(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("skills", "experience", "education", "projects", "certifications", mode="before")
    @classmethod
    def null_list_to_empty(cls, value: object) -> object:
        return [] if value is None else value
