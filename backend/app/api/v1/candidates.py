from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.v1.schemas import CandidateDetailResponse, MatchExplanationResponse
from app.config import Settings, get_settings
from app.services.candidates.store import CandidateStore
from app.services.matches.store import MatchStore

router = APIRouter(prefix="/candidates", tags=["candidates"])


def get_candidate_store(settings: Settings = Depends(get_settings)) -> CandidateStore:
    return CandidateStore(settings)


def get_match_store(settings: Settings = Depends(get_settings)) -> MatchStore:
    return MatchStore(settings)


@router.get("/{candidate_id}", response_model=CandidateDetailResponse)
def get_candidate(
    candidate_id: str,
    match_id: str | None = Query(default=None),
    candidates: CandidateStore = Depends(get_candidate_store),
    matches: MatchStore = Depends(get_match_store),
) -> CandidateDetailResponse:
    resume = candidates.get(candidate_id)
    if resume is None:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Candidate not found", "code": "CANDIDATE_NOT_FOUND"},
        )

    match_result = None
    if match_id:
        explanation = matches.get_explanation(match_id, candidate_id)
        if explanation is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "detail": "Match explanation not found for candidate",
                    "code": "MATCH_EXPLANATION_NOT_FOUND",
                },
            )
        match_result = MatchExplanationResponse.from_domain(explanation)

    return CandidateDetailResponse(
        candidate_id=resume.candidate_id,
        name=resume.name,
        contact=resume.contact,
        skills=resume.skills,
        experience=resume.experience,
        education=resume.education,
        projects=resume.projects,
        certifications=resume.certifications,
        match_result=match_result,
    )


@router.delete("/{candidate_id}", status_code=204)
def delete_candidate(
    candidate_id: str,
    candidates: CandidateStore = Depends(get_candidate_store),
) -> None:
    """Delete stored candidate metadata and upload file (privacy / retention)."""
    deleted = candidates.delete(candidate_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Candidate not found", "code": "CANDIDATE_NOT_FOUND"},
        )
