"""Application tracking: create/list/update the (resume, job, status) records
that power the dashboard's history view.

Creating an application computes the match score at creation time (via
match_service) and freezes it on the row -- scores aren't recomputed on
every read, so historical applications keep the score they had when the
user tracked them even if the underlying models are later retrained.
"""
import uuid

from app.core.exceptions import NotFoundError
from app.models.models import Application, ApplicationStatus
from app.services import job_service, match_service, resume_service
from sqlalchemy.orm import Session


def create_application(
    db: Session,
    resume_id: uuid.UUID,
    job_id: uuid.UUID,
    status: ApplicationStatus = ApplicationStatus.SAVED,
    notes: str | None = None,
) -> Application:
    resume = resume_service.get_resume(db, resume_id)
    job = job_service.get_job(db, job_id)

    match = match_service.compute_match(resume, job)

    application = Application(
        resume_id=resume.id,
        job_id=job.id,
        match_score=match["match_score"],
        calibrated_probability=match["calibrated_probability"],
        tfidf_similarity=match["tfidf_similarity"],
        embedding_similarity=match["embedding_similarity"],
        skill_overlap_ratio=match["skill_overlap_ratio"],
        matched_skills=match["matched_skills"],
        missing_skills=match["missing_skills"],
        extra_skills=match["extra_skills"],
        explanation=match["explanation"],
        status=status,
        notes=notes,
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


def get_application(db: Session, application_id: uuid.UUID) -> Application:
    application = db.get(Application, application_id)
    if application is None:
        raise NotFoundError(f"Application {application_id} not found.")
    return application


def list_applications(
    db: Session,
    status: ApplicationStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Application], int]:
    query = db.query(Application)
    if status is not None:
        query = query.filter(Application.status == status)

    total = query.count()
    items = query.order_by(Application.created_at.desc()).limit(limit).offset(offset).all()
    return items, total


def update_application(db: Session, application_id: uuid.UUID, fields: dict) -> Application:
    """`fields` should come from `payload.model_dump(exclude_unset=True)` in
    the route -- using exclude_unset (not `is not None`) lets a caller
    explicitly set `notes: null` to clear it, while omitting `notes`
    entirely leaves it untouched. A plain `is not None` check can't tell
    those two cases apart."""
    application = get_application(db, application_id)
    for field, value in fields.items():
        setattr(application, field, value)
    db.commit()
    db.refresh(application)
    return application


def delete_application(db: Session, application_id: uuid.UUID) -> None:
    application = get_application(db, application_id)
    db.delete(application)
    db.commit()
