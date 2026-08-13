"""PDF text extraction for uploaded resumes.

Kept as its own thin module so the extraction library (pypdf) can be
swapped later (e.g. for a more robust OCR fallback on scanned resumes)
without touching the route or the resume service's business logic.
"""
import io
import logging

from app.core.exceptions import ValidationError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)

MIN_EXTRACTED_TEXT_LENGTH = 50


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract plain text from a PDF's pages, in order.

    Raises ValidationError (not a bare exception) if the file isn't a
    readable PDF or if extraction yields suspiciously little text --
    the latter usually means the PDF is a scanned image with no text
    layer, which this project doesn't OCR.
    """
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
    except PdfReadError as exc:
        raise ValidationError("Uploaded file is not a valid PDF.") from exc

    if reader.is_encrypted:
        raise ValidationError("Encrypted PDFs are not supported. Please upload an unlocked PDF.")

    pages_text = []
    for page in reader.pages:
        try:
            pages_text.append(page.extract_text() or "")
        except Exception as exc:  # pypdf can raise various parser errors per-page
            logger.warning("pdf_page_extract_failed", extra={"error": str(exc)})

    text = "\n".join(pages_text).strip()

    if len(text) < MIN_EXTRACTED_TEXT_LENGTH:
        raise ValidationError(
            "Could not extract enough text from this PDF. It may be a scanned "
            "image without a text layer -- OCR is not currently supported."
        )

    return text
