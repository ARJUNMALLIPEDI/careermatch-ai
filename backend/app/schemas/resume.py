import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    skills: list[str]
    education_levels: list[str]
    years_experience: int | None
    predicted_category: str | None
    predicted_category_confidence: float | None = Field(None, ge=0, le=1)
    predicted_model_name: str | None
    created_at: datetime


class ResumeDetailResponse(ResumeResponse):
    raw_text: str
