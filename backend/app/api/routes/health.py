from app.services import ml_inference_service
from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    """Liveness/readiness probe. Reports whether the trained model is
    loadable so callers can distinguish "API is up" from "predictions
    will actually work" (relevant right after a fresh `make train`)."""
    return {
        "status": "ok",
        "model_available": ml_inference_service.is_model_available(),
    }
