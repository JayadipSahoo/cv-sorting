from pydantic import BaseModel, ConfigDict, Field, field_validator


class CanonicalSkill(BaseModel):
    """A skill name after conservative alias normalization."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("skill name must not be empty")
        return cleaned
