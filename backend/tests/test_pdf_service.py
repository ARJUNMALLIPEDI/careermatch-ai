import pytest
from app.core.exceptions import ValidationError
from app.services.pdf_service import extract_text_from_pdf


def test_extract_text_rejects_non_pdf_bytes():
    with pytest.raises(ValidationError):
        extract_text_from_pdf(b"this is not a pdf file")


def test_extract_text_rejects_empty_bytes():
    with pytest.raises(ValidationError):
        extract_text_from_pdf(b"")


# NOTE: a happy-path test (real PDF -> extracted text) intentionally isn't
# included here since it requires a binary fixture file. See
# backend/tests/fixtures/README.md for how to add one locally; CI can run
# it once a small sample resume PDF is committed there.
