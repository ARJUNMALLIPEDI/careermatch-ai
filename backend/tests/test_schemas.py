import uuid

import pytest
from app.schemas.job import JobDescriptionCreate
from app.schemas.prediction import PredictionRequest
from pydantic import ValidationError as PydanticValidationError


def test_job_description_rejects_too_short_text():
    with pytest.raises(PydanticValidationError):
        JobDescriptionCreate(text="too short")


def test_job_description_strips_and_accepts_valid_text():
    text = "  " + ("Senior backend engineer. " * 5) + "  "
    payload = JobDescriptionCreate(text=text)
    assert payload.text == text.strip()


def test_job_description_rejects_excessively_long_text():
    with pytest.raises(PydanticValidationError):
        JobDescriptionCreate(text="x" * 20_001)


def test_prediction_request_requires_exactly_one_source():
    with pytest.raises(PydanticValidationError):
        PredictionRequest()  # neither provided


def test_prediction_request_rejects_both_sources():
    with pytest.raises(PydanticValidationError):
        PredictionRequest(
            resume_id=uuid.uuid4(),
            resume_text="x" * 60,
        )


def test_prediction_request_accepts_resume_id_only():
    payload = PredictionRequest(resume_id=uuid.uuid4())
    assert payload.resume_text is None


def test_prediction_request_accepts_resume_text_only():
    payload = PredictionRequest(resume_text="x" * 60)
    assert payload.resume_id is None
