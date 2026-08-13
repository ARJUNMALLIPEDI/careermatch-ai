import uuid

from pydantic import BaseModel, Field


class MatchRequest(BaseModel):
    resume_id: uuid.UUID
    job_id: uuid.UUID


class SkillGapResponse(BaseModel):
    matched_skills: list[str]
    missing_skills: list[str]
    extra_skills: list[str]
    skill_overlap_ratio: float = Field(ge=0, le=1)


class MatchResponse(BaseModel):
    match_score: float = Field(ge=0, le=100)
    calibrated_probability: float | None = Field(None, ge=0, le=1)
    tfidf_similarity: float = Field(ge=-1, le=1)
    embedding_similarity: float = Field(ge=-1, le=1)
    skill_gap: SkillGapResponse
    explanation: dict[str, float] = Field(
        default_factory=dict,
        description="SHAP contribution per signal toward calibrated_probability, if available.",
    )
