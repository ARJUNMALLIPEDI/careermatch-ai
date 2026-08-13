"""Domain-specific exceptions and their FastAPI handlers.

Raising these from services (instead of raising HTTPException deep in
business logic) keeps the service layer framework-agnostic -- services
don't need to import FastAPI at all. The handlers registered in
`main.py` translate each one to the right HTTP status + a consistent
JSON error shape.
"""
import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class CareerMatchError(Exception):
    """Base class for all domain errors."""

    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(self, message: str, *, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(message)


class NotFoundError(CareerMatchError):
    status_code = status.HTTP_404_NOT_FOUND


class ValidationError(CareerMatchError):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT


class UnsupportedFileError(CareerMatchError):
    status_code = status.HTTP_415_UNSUPPORTED_MEDIA_TYPE


class FileTooLargeError(CareerMatchError):
    status_code = status.HTTP_413_CONTENT_TOO_LARGE


class ModelNotAvailableError(CareerMatchError):
    """Raised when ml/artifacts/*.joblib haven't been generated yet (run `make train`)."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(CareerMatchError)
    async def careermatch_error_handler(request: Request, exc: CareerMatchError) -> JSONResponse:
        logger.warning(
            "domain_error",
            extra={"path": request.url.path, "error": exc.message, "details": exc.details},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.__class__.__name__,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_error", extra={"path": request.url.path})
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "InternalServerError", "message": "An unexpected error occurred."},
        )
