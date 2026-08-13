import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

MIN_JOB_TEXT_LENGTH = 50
MAX_JOB_TEXT_LENGTH = 20_000


class JobDescriptionCreate(BaseModel):
    title: str | None = Field(None, max_length=255)
    company: str | None = Field(None, max_length=255)
    text: str = Field(..., description="Full job description text (pasted, not a file).")

    @field_validator("text")
    @classmethod
    def validate_text_length(cls, v: str) -> str:
        stripped = v.strip()
        if len(stripped) < MIN_JOB_TEXT_LENGTH:
            raise ValueError(
                f"Job description text must be at least {MIN_JOB_TEXT_LENGTH} characters."
            )
        if len(stripped) > MAX_JOB_TEXT_LENGTH:
            raise ValueError(
                f"Job description text must be at most {MAX_JOB_TEXT_LENGTH} characters."
            )
        return stripped


class JobDescriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None
    company: str | None
    skills: list[str]
    education_levels: list[str]
    responsibilities: list[str]
    created_at: datetime


class JobDescriptionDetailResponse(JobDescriptionResponse):
    raw_text: str
