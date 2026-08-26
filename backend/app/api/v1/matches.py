from fastapi import APIRouter, Depends, HTTPException

from app.api.v1.schemas import (
    MatchCreateRequest,
    MatchCreateResponse,
    MatchDetailResponse,
    MatchExplanationResponse,
    MatchSummaryItem,
)
from app.config import Settings, get_settings
from app.services.candidates.store import CandidateStore
from app.services.matches.service import MatchService
from app.services.matches.store import MatchStore

router = APIRouter(prefix="/matches", tags=["matches"])


def get_match_store(settings: Settings = Depends(get_settings)) -> MatchStore:
    return MatchStore(settings)


def get_match_service(settings: Settings = Depends(get_settings)) -> MatchService:
    return MatchService(settings)


def get_candidate_store(settings: Settings = Depends(get_settings)) -> CandidateStore:
    return CandidateStore(settings)


@router.post("", response_model=MatchCreateResponse, status_code=202)
def create_match(
    body: MatchCreateRequest,
    service: MatchService = Depends(get_match_service),
) -> MatchCreateResponse:
    try:
        match_id = service.start_match(
            job_id=body.job_id,
            candidate_ids=body.candidate_ids,
        )
    except ValueError as exc:
        message = str(exc)
        if message == "JOB_NOT_FOUND":
            raise HTTPException(
                status_code=404,
                detail={"detail": "Job not found", "code": "JOB_NOT_FOUND"},
            ) from exc
        if message.startswith("CANDIDATE_NOT_FOUND:"):
            raise HTTPException(
                status_code=404,
                detail={
                    "detail": f"Candidate not found: {message.split(':', 1)[1]}",
                    "code": "CANDIDATE_NOT_FOUND",
                },
            ) from exc
        raise HTTPException(
            status_code=400,
            detail={"detail": message, "code": "MATCH_ERROR"},
        ) from exc

    return MatchCreateResponse(
        match_id=match_id,
        status="completed",
        job_id=body.job_id,
        candidate_count=len(body.candidate_ids),
    )


@router.get("/{match_id}", response_model=MatchDetailResponse)
def get_match(
    match_id: str,
    matches: MatchStore = Depends(get_match_store),
    candidates: CandidateStore = Depends(get_candidate_store),
) -> MatchDetailResponse:
    meta = matches.get_match(match_id)
    if meta is None:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Match not found", "code": "MATCH_NOT_FOUND"},
        )

    explanations = matches.list_explanations(match_id)
    results: list[MatchSummaryItem] = []
    for item in explanations:
        resume = candidates.get(item.candidate_id)
        results.append(
            MatchSummaryItem(
                candidate_id=item.candidate_id,
                name=resume.name if resume else None,
                overall_score=item.overall_score,
                recommendation=item.recommendation,
                rank=item.rank,
            )
        )

    return MatchDetailResponse(
        match_id=match_id,
        job_id=meta["job_id"],
        status=meta.get("status", "completed"),
        progress=meta.get("progress"),
        results=results,
    )


@router.get(
    "/{match_id}/candidates/{candidate_id}",
    response_model=MatchExplanationResponse,
)
def get_match_candidate_explanation(
    match_id: str,
    candidate_id: str,
    matches: MatchStore = Depends(get_match_store),
) -> MatchExplanationResponse:
    explanation = matches.get_explanation(match_id, candidate_id)
    if explanation is None:
        raise HTTPException(
            status_code=404,
            detail={
                "detail": "Match explanation not found",
                "code": "MATCH_EXPLANATION_NOT_FOUND",
            },
        )
    return MatchExplanationResponse.from_domain(explanation)
