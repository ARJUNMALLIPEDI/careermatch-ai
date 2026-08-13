"""Resume ingestion: PDF -> text -> parsed fields -> DB row (+ optional prediction)."""
import logging
import uuid

from app.core.config import get_settings
from app.core.exceptions import FileTooLargeError, NotFoundError, UnsupportedFileError
from app.models.models import Resume
from app.services import ml_inference_service
from app.services.pdf_service import extract_text_from_pdf
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def validate_upload(filename: str, content_type: str, size_bytes: int) -> None:
    settings = get_settings()
    if content_type not in settings.allowed_resume_content_types:
        raise UnsupportedFileError(
            f"Unsupported file type '{content_type}'. Only PDF resumes are accepted."
        )
    if size_bytes > settings.max_resume_upload_bytes:
        raise FileTooLargeError(
            f"File exceeds the {settings.max_resume_upload_mb}MB upload limit."
        )
    if not filename.lower().endswith(".pdf"):
        raise UnsupportedFileError("File must have a .pdf extension.")


def create_resume_from_pdf(
    db: Session, filename: str, file_bytes: bytes, predict: bool = True
) -> Resume:
    from ml.src.text_parsing import parse_document

    raw_text = extract_text_from_pdf(file_bytes)
    parsed = parse_document(raw_text)

    resume = Resume(
        filename=filename,
        raw_text=raw_text,
        clean_text=parsed.clean_text,
        skills=parsed.skills,
        education_levels=parsed.education_levels,
        years_experience=parsed.years_experience,
    )

    if predict and ml_inference_service.is_model_available():
        try:
            prediction = ml_inference_service.predict_category(raw_text)
            resume.predicted_category = prediction["predicted_category"]
            resume.predicted_category_confidence = prediction["confidence"]
            resume.predicted_model_name = prediction["model_name"]
        except Exception:
            # Prediction is best-effort at upload time; the /predict
            # endpoint can always be called explicitly afterward. A
            # failed prediction should never block the resume upload.
            logger.exception("resume_upload_prediction_failed", extra={"filename": filename})

    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


def get_resume(db: Session, resume_id: uuid.UUID) -> Resume:
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise NotFoundError(f"Resume {resume_id} not found.")
    return resume


def list_resumes(db: Session, limit: int = 50, offset: int = 0) -> tuple[list[Resume], int]:
    total = db.query(Resume).count()
    items = (
        db.query(Resume)
        .order_by(Resume.created_at.desc())
        .limit(limit)
        .offset(offset)
        .all()
    )
    return items, total
