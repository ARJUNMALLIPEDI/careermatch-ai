import uuid

from pydantic import BaseModel, Field, model_validator


class PredictionRequest(BaseModel):
    """Predict job category for either an already-uploaded resume, or raw text.

    Exactly one of `resume_id` / `resume_text` must be provided -- accepting
    both would leave it ambiguous which one wins.
    """

    resume_id: uuid.UUID | None = None
    resume_text: str | None = Field(None, min_length=50)

    @model_validator(mode="after")
    def exactly_one_source(self) -> "PredictionRequest":
        if bool(self.resume_id) == bool(self.resume_text):
            raise ValueError("Provide exactly one of `resume_id` or `resume_text`.")
        return self


class CategoryProbability(BaseModel):
    category: str
    probability: float = Field(ge=0, le=1)


class PredictionResponse(BaseModel):
    predicted_category: str
    confidence: float = Field(ge=0, le=1)
    model_name: str
    top_k: list[CategoryProbability]
