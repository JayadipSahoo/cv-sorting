from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class LLMJobSemantics(BaseModel):
    """Semantic fields expected from JD LLM extraction."""

    model_config = ConfigDict(extra="ignore")

    title: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    experience_required_years: float | None = Field(default=None, ge=0)
    education_requirements: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)

    @field_validator("title", mode="before")
    @classmethod
    def blank_title_to_none(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator(
        "required_skills",
        "preferred_skills",
        "responsibilities",
        "education_requirements",
        "keywords",
        mode="before",
    )
    @classmethod
    def null_list_to_empty(cls, value: object) -> object:
        return [] if value is None else value

    @field_validator("experience_required_years", mode="before")
    @classmethod
    def blank_experience_to_none(cls, value: object) -> object:
        if value is None or value == "":
            return None
        return value

    @model_validator(mode="after")
    def keep_required_and_preferred_separate(self) -> "LLMJobSemantics":
        required_lower = {skill.strip().lower() for skill in self.required_skills if skill.strip()}
        cleaned_preferred: list[str] = []
        for skill in self.preferred_skills:
            normalized = skill.strip()
            if normalized and normalized.lower() not in required_lower:
                cleaned_preferred.append(normalized)
        self.preferred_skills = cleaned_preferred
        self.required_skills = [skill.strip() for skill in self.required_skills if skill.strip()]
        self.responsibilities = [item.strip() for item in self.responsibilities if item.strip()]
        self.education_requirements = [
            item.strip() for item in self.education_requirements if item.strip()
        ]
        self.keywords = [item.strip() for item in self.keywords if item.strip()]
        return self
