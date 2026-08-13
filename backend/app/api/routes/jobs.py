import uuid

from app.api.deps import PaginationParams, get_db
from app.schemas.job import (
    JobDescriptionCreate,
    JobDescriptionDetailResponse,
    JobDescriptionResponse,
)
from app.services import job_service
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobDescriptionDetailResponse, status_code=201)
def create_job(
    payload: JobDescriptionCreate, db: Session = Depends(get_db)
) -> JobDescriptionDetailResponse:
    """'Job analysis': parses the pasted description into skills, education
    requirements, and responsibilities, and persists it for later matching."""
    job = job_service.create_job(db, payload.title, payload.company, payload.text)
    return JobDescriptionDetailResponse.model_validate(job)


@router.get("/{job_id}", response_model=JobDescriptionDetailResponse)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db)) -> JobDescriptionDetailResponse:
    job = job_service.get_job(db, job_id)
    return JobDescriptionDetailResponse.model_validate(job)


@router.get("", response_model=list[JobDescriptionResponse])
def list_jobs(
    pagination: PaginationParams = Depends(), db: Session = Depends(get_db)
) -> list[JobDescriptionResponse]:
    items, _ = job_service.list_jobs(db, pagination.limit, pagination.offset)
    return [JobDescriptionResponse.model_validate(item) for item in items]
