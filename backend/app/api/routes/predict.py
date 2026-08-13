from app.api.deps import get_db
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services import ml_inference_service, resume_service
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

router = APIRouter(prefix="/predict", tags=["prediction"])


@router.post("", response_model=PredictionResponse)
def predict_job_category(
    payload: PredictionRequest, db: Session = Depends(get_db)
) -> PredictionResponse:
    """Predict job category for a resume already on file, or for raw text
    (e.g. a quick check before uploading). Raises 503 via
    ModelNotAvailableError if `make train` hasn't been run yet."""
    if payload.resume_id is not None:
        resume = resume_service.get_resume(db, payload.resume_id)
        text = resume.raw_text
    else:
        text = payload.resume_text

    result = ml_inference_service.predict_category(text)
    return PredictionResponse(**result)
