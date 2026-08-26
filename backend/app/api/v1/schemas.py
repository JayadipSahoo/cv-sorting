from pydantic import BaseModel, Field

from app.domain.evaluation import Recommendation, RequirementScore
from app.domain.explanation import MatchExplanation
from app.domain.resume import Certification, Contact, Education, Experience, Project
from app.domain.scoring import ComponentScore


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str


class ErrorResponse(BaseModel):
    detail: str
    code: str


class ResumeUploadItem(BaseModel):
    candidate_id: str
    filename: str
    status: str
    extraction_status: str | None = None
    structured_status: str | None = None
    error: str | None = None
    error_code: str | None = None


class ResumeUploadResponse(BaseModel):
    candidates: list[ResumeUploadItem]


class JobCreateRequest(BaseModel):
    title: str | None = None
    text: str


class JobCreateResponse(BaseModel):
    job_id: str
    title: str
    status: str
    structured_status: str | None = None
    error: str | None = None
    error_code: str | None = None


class MatchExplanationResponse(BaseModel):
    match_id: str
    candidate_id: str
    job_id: str
    overall_score: int
    component_scores: list[ComponentScore]
    requirement_scores: list[RequirementScore]
    strengths: list[str]
    gaps: list[str]
    recommendation: Recommendation
    rank: int | None = None
    quality_notes: list[str] = Field(default_factory=list)

    @classmethod
    def from_domain(cls, explanation: MatchExplanation) -> "MatchExplanationResponse":
        return cls.model_validate(explanation.model_dump(mode="json"))


class CandidateDetailResponse(BaseModel):
    candidate_id: str
    name: str
    contact: Contact
    skills: list[str]
    experience: list[Experience]
    education: list[Education]
    projects: list[Project]
    certifications: list[Certification]
    match_result: MatchExplanationResponse | None = None


class MatchSummaryItem(BaseModel):
    candidate_id: str
    name: str | None = None
    overall_score: int
    recommendation: Recommendation
    rank: int | None = None


class MatchDetailResponse(BaseModel):
    match_id: str
    job_id: str
    status: str
    progress: dict[str, int] | None = None
    results: list[MatchSummaryItem]


class MatchCreateRequest(BaseModel):
    job_id: str
    candidate_ids: list[str] = Field(min_length=1)


class MatchCreateResponse(BaseModel):
    match_id: str
    status: str
    job_id: str
    candidate_count: int
