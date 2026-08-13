from app.api.deps import get_db
from app.schemas.analytics import DashboardStats
from app.services import analytics_service
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)) -> DashboardStats:
    """Powers the frontend dashboard: counts, average match score, status
    breakdown, and the most common matched/missing skills across all
    tracked applications."""
    stats = analytics_service.get_dashboard_stats(db)
    return DashboardStats(**stats)
