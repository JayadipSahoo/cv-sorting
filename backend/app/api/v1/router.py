from fastapi import APIRouter

from app.api.v1 import candidates, health, jobs, matches, resumes

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(resumes.router)
api_router.include_router(jobs.router)
api_router.include_router(candidates.router)
api_router.include_router(matches.router)
