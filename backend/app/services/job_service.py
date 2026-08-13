"""Job description ingestion: pasted text -> parsed fields -> DB row."""
import uuid

from app.core.exceptions import NotFoundError
from app.models.models import JobDescription
from sqlalchemy.orm import Session


def create_job(db: Session, title: str | None, company: str | None, text: str) -> JobDescription:
    from ml.src.text_parsing import parse_document

    parsed = parse_document(text)

    job = JobDescription(
        title=title,
        company=company,
        raw_text=text,
        clean_text=parsed.clean_text,
        skills=parsed.skills,
        education_levels=parsed.education_levels,
        responsibilities=parsed.responsibilities,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def get_job(db: Session, job_id: uuid.UUID) -> JobDescription:
    job = db.get(JobDescription, job_id)
    if job is None:
        raise NotFoundError(f"Job description {job_id} not found.")
    return job


def list_jobs(db: Session, limit: int = 50, offset: int = 0) -> tuple[list[JobDescription], int]:
    total = db.query(JobDescription).count()
    items = (
        db.query(JobDescription)
        .order_by(JobDescription.created_at.desc())
        .limit(limit)
        .offset(offset)
        .all()
    )
    return items, total
