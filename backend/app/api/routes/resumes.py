import uuid

from app.api.deps import PaginationParams, get_db
from app.schemas.resume import ResumeDetailResponse, ResumeResponse
from app.services import resume_service
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("", response_model=ResumeDetailResponse, status_code=201)
async def upload_resume(
    file: UploadFile = File(..., description="Resume as a PDF file."),
    db: Session = Depends(get_db),
) -> ResumeDetailResponse:
    file_bytes = await file.read()
    resume_service.validate_upload(file.filename or "", file.content_type or "", len(file_bytes))
    resume = resume_service.create_resume_from_pdf(db, file.filename, file_bytes)
    return ResumeDetailResponse.model_validate(resume)


@router.get("/{resume_id}", response_model=ResumeDetailResponse)
def get_resume(resume_id: uuid.UUID, db: Session = Depends(get_db)) -> ResumeDetailResponse:
    resume = resume_service.get_resume(db, resume_id)
    return ResumeDetailResponse.model_validate(resume)


@router.get("", response_model=list[ResumeResponse])
def list_resumes(
    pagination: PaginationParams = Depends(), db: Session = Depends(get_db)
) -> list[ResumeResponse]:
    items, _ = resume_service.list_resumes(db, pagination.limit, pagination.offset)
    return [ResumeResponse.model_validate(item) for item in items]
