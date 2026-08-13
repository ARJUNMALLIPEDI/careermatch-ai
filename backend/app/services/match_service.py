"""Compatibility scoring between a stored resume and a stored job description.

Thin adapter over `ml/src/match_score.py`: reuses the same TF-IDF
vectorizer that the category model was trained with (via
`ml_inference_service.get_vectorizer()`) so there is one vectorizer per
process, not one per feature. See match_score.py's module docstring for
the honest disclosure on the calibration model's weak-supervision labels.
"""
import math

from app.models.models import JobDescription, Resume
from app.services import ml_inference_service


def compute_match(resume: Resume, job: JobDescription) -> dict:
    from ml.src.match_score import score_pair

    vectorizer = ml_inference_service.get_vectorizer()
    result = score_pair(resume.raw_text, job.raw_text, vectorizer)

    # score_pair returns NaN for calibrated_probability when the
    # calibration model hasn't been trained yet (`make train-match`);
    # surface that as null rather than a NaN that breaks JSON encoding.
    calibrated = result.calibrated_probability
    calibrated = None if calibrated is None or math.isnan(calibrated) else calibrated

    return {
        "match_score": result.match_score,
        "calibrated_probability": calibrated,
        "tfidf_similarity": result.tfidf_similarity,
        "embedding_similarity": result.embedding_similarity,
        "skill_overlap_ratio": result.skill_overlap_ratio,
        "matched_skills": result.matched_skills,
        "missing_skills": result.missing_skills,
        "extra_skills": result.extra_skills,
        "explanation": result.explanation,
    }
