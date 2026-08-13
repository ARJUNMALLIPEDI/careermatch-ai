import uuid

from app.api.deps import get_db
from app.schemas.match import MatchRequest, MatchResponse, SkillGapResponse
from app.services import job_service, match_service, resume_service
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

router = APIRouter(prefix="/matches", tags=["matching"])


@router.post("", response_model=MatchResponse)
def compute_match(payload: MatchRequest, db: Session = Depends(get_db)) -> MatchResponse:
    """Full compatibility score: rule-based match_score (0-100, primary/
    user-facing), the learned calibration model's probability (if trained),
    similarity signals, and the skill gap breakdown."""
    resume = resume_service.get_resume(db, payload.resume_id)
    job = job_service.get_job(db, payload.job_id)
    result = match_service.compute_match(resume, job)

    return MatchResponse(
        match_score=result["match_score"],
        calibrated_probability=result["calibrated_probability"],
        tfidf_similarity=result["tfidf_similarity"],
        embedding_similarity=result["embedding_similarity"],
        skill_gap=SkillGapResponse(
            matched_skills=result["matched_skills"],
            missing_skills=result["missing_skills"],
            extra_skills=result["extra_skills"],
            skill_overlap_ratio=result["skill_overlap_ratio"],
        ),
        explanation=result["explanation"],
    )


@router.get("/skill-gap", response_model=SkillGapResponse)
def skill_gap(
    resume_id: uuid.UUID = Query(...),
    job_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
) -> SkillGapResponse:
    """Dedicated skill-gap-analysis endpoint -- same underlying computation
    as POST /matches, exposed separately for callers that only need the
    matched/missing/extra skill breakdown without the full match payload."""
    resume = resume_service.get_resume(db, resume_id)
    job = job_service.get_job(db, job_id)
    result = match_service.compute_match(resume, job)

    return SkillGapResponse(
        matched_skills=result["matched_skills"],
        missing_skills=result["missing_skills"],
        extra_skills=result["extra_skills"],
        skill_overlap_ratio=result["skill_overlap_ratio"],
    )
