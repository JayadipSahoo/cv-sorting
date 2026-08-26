from pydantic import BaseModel, ConfigDict, Field, field_validator


class Contact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str | None = None
    phone: str | None = None

    @field_validator("email", mode="before")
    @classmethod
    def empty_email_to_none(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("phone", mode="before")
    @classmethod
    def empty_phone_to_none(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value


class Experience(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: str
    role: str
    years: float | None = Field(default=None, ge=0)
    skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)

    @field_validator("years", mode="before")
    @classmethod
    def blank_years_to_none(cls, value: object) -> object:
        if value is None or value == "":
            return None
        return value


class Education(BaseModel):
    model_config = ConfigDict(extra="forbid")

    degree: str
    field: str | None = None
    institution: str | None = None


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)


class Certification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    issuer: str | None = None
    year: int | None = None


class Resume(BaseModel):
    """Structured resume representation for a candidate."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    name: str
    contact: Contact = Field(default_factory=Contact)
    skills: list[str] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def name_must_be_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be empty")
        return cleaned
