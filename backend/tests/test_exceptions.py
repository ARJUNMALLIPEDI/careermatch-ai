from app.core.exceptions import (
    FileTooLargeError,
    ModelNotAvailableError,
    NotFoundError,
    UnsupportedFileError,
    ValidationError,
)
from fastapi import status


def test_not_found_error_status_code():
    assert NotFoundError("missing").status_code == status.HTTP_404_NOT_FOUND


def test_validation_error_status_code():
    assert ValidationError("bad input").status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_unsupported_file_error_status_code():
    assert UnsupportedFileError("bad type").status_code == status.HTTP_415_UNSUPPORTED_MEDIA_TYPE


def test_file_too_large_error_status_code():
    assert FileTooLargeError("too big").status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE


def test_model_not_available_error_status_code():
    assert ModelNotAvailableError("no model").status_code == status.HTTP_503_SERVICE_UNAVAILABLE


def test_error_carries_message_and_details():
    exc = NotFoundError("resume not found", details={"resume_id": "abc"})
    assert exc.message == "resume not found"
    assert exc.details == {"resume_id": "abc"}
