from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class SkillGapItem(BaseModel):
    skill: str
    market_demand_pct: float
    resume_has: bool
    priority: str = ""


class GapReportResponse(BaseModel):
    id: UUID
    task_id: UUID
    overall_match_score: dict
    skill_gap: dict
    experience_gap: dict
    education_gap: dict
    salary_positioning: dict
    market_summary: dict
    recommendations: list[dict]
    narrative_report: str
    created_at: datetime

    model_config = {"from_attributes": True}
