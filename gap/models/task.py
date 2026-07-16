import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum as SAEnum, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID

from .base import Base


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    PARSING_RESUME = "parsing_resume"
    CRAWLING = "crawling"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"


class AnalysisTask(Base):
    __tablename__ = "analysis_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = Column(SAEnum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    keywords = Column(JSON, nullable=False)
    city = Column(String(50), nullable=False)
    city_code = Column(String(20), nullable=False)
    resume_filename = Column(String(255), nullable=False)
    resume_storage_path = Column(String(500), nullable=False)
    structured_resume = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
