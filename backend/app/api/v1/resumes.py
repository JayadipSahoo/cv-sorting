import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api.v1.schemas import ResumeUploadItem, ResumeUploadResponse
from app.config import Settings, get_settings
from app.providers.storage.exceptions import FileValidationError
from app.services.ingestion.service import ResumeIngestionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/resumes", tags=["resumes"])


def get_ingestion_service(
    settings: Settings = Depends(get_settings),
) -> ResumeIngestionService:
    return ResumeIngestionService(settings)


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=201,
)
async def upload_resumes(
    files: list[UploadFile] = File(...),
    service: ResumeIngestionService = Depends(get_ingestion_service),
) -> ResumeUploadResponse:
    if not files:
        raise HTTPException(
            status_code=422,
            detail="No files provided",
        )

    candidates: list[ResumeUploadItem] = []
    for upload in files:
        content = await upload.read()
        try:
            result = service.ingest(
                filename=upload.filename or "",
                content=content,
                content_type=upload.content_type,
            )
        except FileValidationError:
            raise

        candidates.append(
            ResumeUploadItem(
                candidate_id=result.candidate_id,
                filename=result.filename,
                status=result.status,
                extraction_status=result.extraction_status,
                structured_status=result.structured_status,
                error=result.error,
                error_code=result.error_code,
            )
        )
        logger.info(
            "Resume ingested",
            extra={
                "extra_fields": {
                    "candidate_id": result.candidate_id,
                    "status": result.status,
                    "size_bytes": result.size_bytes,
                }
            },
        )

    return ResumeUploadResponse(candidates=candidates)
