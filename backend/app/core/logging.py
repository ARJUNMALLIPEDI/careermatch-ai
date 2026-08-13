"""Structured JSON logging setup.

JSON logs (via python-json-logger) so that in any real deployment
(CloudWatch, Datadog, etc.) log fields are queryable rather than
grep-only free text. Configured once at app startup via `configure_logging()`.
"""
import logging
import sys

from pythonjsonlogger import jsonlogger

from .config import get_settings


def configure_logging() -> None:
    settings = get_settings()
    root = logging.getLogger()
    root.setLevel(settings.log_level.upper())

    # Avoid duplicate handlers if configure_logging() is called more than
    # once (e.g. under uvicorn's reload watcher).
    root.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        rename_fields={"asctime": "timestamp", "levelname": "level", "name": "logger"},
    )
    handler.setFormatter(formatter)
    root.addHandler(handler)

    # Quiet noisy third-party loggers unless we're in debug mode.
    if not settings.debug:
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
        logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
