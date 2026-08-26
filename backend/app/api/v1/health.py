import logging

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.v1.schemas import HealthResponse
from app.config import Settings, get_settings
from app.db.session import check_database_connection, get_db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    db_connected = check_database_connection(db)
    database_status = "connected" if db_connected else "disconnected"

    if not db_connected:
        logger.warning("Health check failed: database disconnected")
        response.status_code = 503

    return HealthResponse(
        status="healthy" if db_connected else "degraded",
        version=settings.app_version,
        database=database_status,
    )
