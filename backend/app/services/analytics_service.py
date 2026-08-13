"""Aggregate stats for the dashboard: counts, average match score, status
breakdown, and the most frequently matched/missing skills across all
tracked applications.

All computed with plain SQLAlchemy queries + in-Python counting over the
JSON skill lists (skill lists are small, so this is simpler and more
portable across DB backends than JSON-array aggregation in SQL).
"""
from collections import Counter

from app.models.models import Application, JobDescription, Resume
from sqlalchemy import func
from sqlalchemy.orm import Session


def get_dashboard_stats(db: Session) -> dict:
    total_resumes = db.query(func.count(Resume.id)).scalar() or 0
    total_jobs = db.query(func.count(JobDescription.id)).scalar() or 0
    total_applications = db.query(func.count(Application.id)).scalar() or 0

    avg_score = db.query(func.avg(Application.match_score)).scalar()
    average_match_score = round(float(avg_score), 2) if avg_score is not None else None

    status_rows = (
        db.query(Application.status, func.count(Application.id))
        .group_by(Application.status)
        .all()
    )
    status_breakdown = [{"status": status.value, "count": count} for status, count in status_rows]

    matched_counter: Counter = Counter()
    missing_counter: Counter = Counter()
    for matched, missing in db.query(Application.matched_skills, Application.missing_skills).all():
        matched_counter.update(matched or [])
        missing_counter.update(missing or [])

    return {
        "total_resumes": total_resumes,
        "total_jobs": total_jobs,
        "total_applications": total_applications,
        "average_match_score": average_match_score,
        "status_breakdown": status_breakdown,
        "most_common_matched_skills": [
            {"skill": skill, "count": count} for skill, count in matched_counter.most_common(10)
        ],
        "most_common_missing_skills": [
            {"skill": skill, "count": count} for skill, count in missing_counter.most_common(10)
        ],
    }
