"""initial tables

Revision ID: 001
Revises:
Create Date: 2026-05-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "analysis_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("keywords", postgresql.JSON(), nullable=False),
        sa.Column("city", sa.String(50), nullable=False),
        sa.Column("city_code", sa.String(20), nullable=False),
        sa.Column("resume_filename", sa.String(255), nullable=False),
        sa.Column("resume_storage_path", sa.String(500), nullable=False),
        sa.Column("structured_resume", postgresql.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "cached_jds",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(100), nullable=False),
        sa.Column("keyword", sa.String(100), nullable=False),
        sa.Column("city", sa.String(50), nullable=False),
        sa.Column("job_title", sa.Text(), nullable=False),
        sa.Column("company_name", sa.Text(), nullable=False),
        sa.Column("salary_text", sa.String(255), nullable=True),
        sa.Column("experience_text", sa.String(255), nullable=True),
        sa.Column("education_text", sa.String(255), nullable=True),
        sa.Column("description_text", sa.Text(), nullable=True),
        sa.Column("company_text", sa.Text(), nullable=True),
        sa.Column("job_url", sa.Text(), nullable=True),
        sa.Column("job_tags", postgresql.JSON(), nullable=True),
        sa.Column("requirement_text", sa.Text(), nullable=True),
        sa.Column("bonus_text", sa.Text(), nullable=True),
        sa.Column("skill_terms", postgresql.JSON(), nullable=True),
        sa.Column("matched_keywords", postgresql.JSON(), nullable=True),
        sa.Column("salary_min_k", sa.Integer(), nullable=True),
        sa.Column("salary_max_k", sa.Integer(), nullable=True),
        sa.Column("exp_min_years", sa.Integer(), nullable=True),
        sa.Column("exp_max_years", sa.Integer(), nullable=True),
        sa.Column("education_level", sa.String(50), nullable=True),
        sa.Column("llm_labels", postgresql.JSON(), nullable=True),
        sa.Column("crawled_at", sa.DateTime(), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_cached_jds_keyword_city", "cached_jds", ["keyword", "city"])
    op.create_index("ix_cached_jds_expires", "cached_jds", ["expires_at"])
    op.create_index("ix_cached_jds_job_id", "cached_jds", ["job_id"], unique=True)

    op.create_table(
        "gap_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("task_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("analysis_tasks.id"), nullable=False),
        sa.Column("overall_match_score", postgresql.JSON(), nullable=True),
        sa.Column("skill_gap", postgresql.JSON(), nullable=True),
        sa.Column("experience_gap", postgresql.JSON(), nullable=True),
        sa.Column("education_gap", postgresql.JSON(), nullable=True),
        sa.Column("salary_positioning", postgresql.JSON(), nullable=True),
        sa.Column("market_summary", postgresql.JSON(), nullable=True),
        sa.Column("recommendations", postgresql.JSON(), nullable=True),
        sa.Column("narrative_report", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("gap_reports")
    op.drop_table("cached_jds")
    op.drop_table("analysis_tasks")
