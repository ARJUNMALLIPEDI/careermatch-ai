"""FastAPI application entrypoint.

`app.*` modules (this package) use absolute imports like `from app.core
...`, so `backend/` must be on sys.path; service modules also import
`ml.src.*` directly, so the repo root must be on sys.path too. Run from
the repo root with both satisfied at once (see `make backend-run`):

    PYTHONPATH=. uvicorn app.main:app --reload --app-dir backend

`create_app()` is a factory (rather than a bare module-level `app`) so
tests can construct isolated app instances if needed (e.g. with
dependency overrides for the DB session).
"""
import logging
import time
import uuid

from app.api.routes import analytics, applications, health, jobs, matches, predict, resumes
from app.core.config import get_settings
from app.core.database import init_db
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()

    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        description=(
            "CareerMatch AI: resume/job parsing, ML-based job-category "
            "prediction, and explainable resume<->job compatibility scoring."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        request_id = str(uuid.uuid4())
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "request_completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        response.headers["X-Request-ID"] = request_id
        return response

    register_exception_handlers(app)

    app.include_router(health.router, prefix="/api")
    app.include_router(resumes.router, prefix="/api")
    app.include_router(jobs.router, prefix="/api")
    app.include_router(predict.router, prefix="/api")
    app.include_router(matches.router, prefix="/api")
    app.include_router(applications.router, prefix="/api")
    app.include_router(analytics.router, prefix="/api")

    @app.on_event("startup")
    def on_startup() -> None:
        init_db()
        logger.info("app_startup", extra={"environment": settings.environment})

    return app


app = create_app()
