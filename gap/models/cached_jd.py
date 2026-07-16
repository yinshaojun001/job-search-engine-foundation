from datetime import datetime

from sqlalchemy import Column, DateTime, Index, Integer, JSON, String, Text

from .base import Base


class CachedJobDescription(Base):
    __tablename__ = "cached_jds"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(100), nullable=False)
    keyword = Column(String(100), nullable=False)
    city = Column(String(50), nullable=False)
    job_title = Column(Text, nullable=False)
    company_name = Column(Text, nullable=False)
    salary_text = Column(String(255))
    experience_text = Column(String(255))
    education_text = Column(String(255))
    description_text = Column(Text)
    company_text = Column(Text)
    job_url = Column(Text)
    job_tags = Column(JSON, default=list)
    requirement_text = Column(Text)
    bonus_text = Column(Text)
    skill_terms = Column(JSON, default=list)
    matched_keywords = Column(JSON, default=list)
    salary_min_k = Column(Integer, nullable=True)
    salary_max_k = Column(Integer, nullable=True)
    exp_min_years = Column(Integer, nullable=True)
    exp_max_years = Column(Integer, nullable=True)
    education_level = Column(String(50))
    llm_labels = Column(JSON, nullable=True)
    crawled_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)

    __table_args__ = (
        Index("ix_cached_jds_keyword_city", "keyword", "city"),
        Index("ix_cached_jds_expires", "expires_at"),
        Index("ix_cached_jds_job_id", "job_id", unique=True),
    )
