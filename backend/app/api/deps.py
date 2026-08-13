"""Shared FastAPI dependencies for the route layer."""
from app.core.database import get_db  # re-exported so routes only import from app.api.deps
from fastapi import Query

__all__ = ["get_db", "PaginationParams"]


class PaginationParams:
    def __init__(
        self,
        limit: int = Query(50, ge=1, le=200, description="Max items to return."),
        offset: int = Query(0, ge=0, description="Number of items to skip."),
    ):
        self.limit = limit
        self.offset = offset
