import logging

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.v1.schemas import JobCreateRequest, JobCreateResponse
from app.config import Settings, get_settings
from app.providers.storage.exceptions import FileValidationError
from app.services.jobs.service import CreatedJob, JobService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])


def get_job_service(settings: Settings = Depends(get_settings)) -> JobService:
    return JobService(settings)


def _to_response(result: CreatedJob) -> JobCreateResponse:
    return JobCreateResponse(
        job_id=result.job_id,
        title=result.title,
        status=result.status,
        structured_status=result.structured_status,
        error=result.error,
        error_code=result.error_code,
    )


@router.post("", response_model=JobCreateResponse, status_code=201)
async def create_job(
    request: Request,
    service: JobService = Depends(get_job_service),
) -> JobCreateResponse:
    content_type = request.headers.get("content-type", "")

    try:
        if content_type.startswith("multipart/form-data"):
            form = await request.form()
            title = form.get("title")
            text = form.get("text")
            upload = form.get("file")

            title_str = str(title).strip() if title else None
            if upload is not None and hasattr(upload, "read"):
                content = await upload.read()
                result = service.create_from_upload(
                    title=title_str,
                    filename=getattr(upload, "filename", "") or "",
                    content=content,
                    content_type=getattr(upload, "content_type", None),
                )
            elif text is not None and str(text).strip():
                result = service.create_from_text(title=title_str, text=str(text))
            else:
                raise FileValidationError(
                    "Provide either 'text' or 'file' in multipart form",
                    code="MISSING_JOB_INPUT",
                )
        else:
            body = JobCreateRequest.model_validate(await request.json())
            result = service.create_from_text(title=body.title, text=body.text)
    except FileValidationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"detail": exc.message, "code": exc.code},
        ) from exc

    logger.info(
        "Job created",
        extra={"extra_fields": {"job_id": result.job_id, "status": result.status}},
    )
    return _to_response(result)


@router.delete("/{job_id}", status_code=204)
def delete_job(
    job_id: str,
    service: JobService = Depends(get_job_service),
) -> None:
    """Delete stored job description metadata."""
    if not service.delete(job_id):
        raise HTTPException(
            status_code=404,
            detail={"detail": "Job not found", "code": "JOB_NOT_FOUND"},
        )
