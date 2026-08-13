import uuid

from app.api.deps import PaginationParams, get_db
from app.core.enums import ApplicationStatus
from app.schemas.application import (
    ApplicationCreate,
    ApplicationListResponse,
    ApplicationResponse,
    ApplicationUpdate,
)
from app.services import application_service
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("", response_model=ApplicationResponse, status_code=201)
def create_application(
    payload: ApplicationCreate, db: Session = Depends(get_db)
) -> ApplicationResponse:
    """Track a (resume, job) pairing. Computes and freezes the match score
    at creation time -- see application_service module docstring."""
    application = application_service.create_application(
        db, payload.resume_id, payload.job_id, payload.status, payload.notes
    )
    return ApplicationResponse.model_validate(application)


@router.get("", response_model=ApplicationListResponse)
def list_applications(
    status: ApplicationStatus | None = Query(None),
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
) -> ApplicationListResponse:
    items, total = application_service.list_applications(
        db, status, pagination.limit, pagination.offset
    )
    return ApplicationListResponse(
        items=[ApplicationResponse.model_validate(item) for item in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: uuid.UUID, db: Session = Depends(get_db)
) -> ApplicationResponse:
    application = application_service.get_application(db, application_id)
    return ApplicationResponse.model_validate(application)


@router.patch("/{application_id}", response_model=ApplicationResponse)
def update_application(
    application_id: uuid.UUID, payload: ApplicationUpdate, db: Session = Depends(get_db)
) -> ApplicationResponse:
    # exclude_unset: only fields the caller actually sent are applied, so
    # `{"notes": null}` clears notes but omitting `notes` leaves it as-is.
    fields = payload.model_dump(exclude_unset=True)
    application = application_service.update_application(db, application_id, fields)
    return ApplicationResponse.model_validate(application)


@router.delete("/{application_id}", status_code=204)
def delete_application(application_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    application_service.delete_application(db, application_id)
