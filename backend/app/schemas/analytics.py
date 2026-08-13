from pydantic import BaseModel


class SkillFrequency(BaseModel):
    skill: str
    count: int


class ApplicationStatusBreakdown(BaseModel):
    status: str
    count: int


class DashboardStats(BaseModel):
    total_resumes: int
    total_jobs: int
    total_applications: int
    average_match_score: float | None
    status_breakdown: list[ApplicationStatusBreakdown]
    most_common_missing_skills: list[SkillFrequency]
    most_common_matched_skills: list[SkillFrequency]
