import uuid
from datetime import datetime

from app.core.enums import ApplicationStatus
from pydantic import BaseModel, ConfigDict, Field


class ApplicationCreate(BaseModel):
    resume_id: uuid.UUID
    job_id: uuid.UUID
    status: ApplicationStatus = ApplicationStatus.SAVED
    notes: str | None = Field(None, max_length=2000)


class ApplicationUpdate(BaseModel):
    """All fields optional -- PATCH semantics, only provided fields change."""

    status: ApplicationStatus | None = None
    notes: str | None = Field(None, max_length=2000)


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    resume_id: uuid.UUID
    job_id: uuid.UUID
    match_score: float
    calibrated_probability: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    extra_skills: list[str]
    status: ApplicationStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ApplicationListResponse(BaseModel):
    items: list[ApplicationResponse]
    total: int
    limit: int
    offset: int
