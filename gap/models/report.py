import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, JSON, Text
from sqlalchemy.dialects.postgresql import UUID

from .base import Base


class GapReport(Base):
    __tablename__ = "gap_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("analysis_tasks.id"), nullable=False)
    overall_match_score = Column(JSON)
    skill_gap = Column(JSON)
    experience_gap = Column(JSON)
    education_gap = Column(JSON)
    salary_positioning = Column(JSON)
    market_summary = Column(JSON)
    recommendations = Column(JSON)
    narrative_report = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
