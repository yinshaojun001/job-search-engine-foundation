from datetime import datetime

from gap.models.base import SessionLocal
from gap.models.report import GapReport
from gap.models.task import AnalysisTask, TaskStatus
from gap.tasks.celery_app import celery_app


@celery_app.task(bind=True, max_retries=1)
def run_analysis_pipeline(self, task_id: str):
    db = SessionLocal()
    try:
        task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
        if not task:
            return

        # Step 1: Parse Resume
        task.status = TaskStatus.PARSING_RESUME
        db.commit()

        from gap.services.resume_parser import parse_resume

        structured_resume = parse_resume(task.resume_storage_path)
        task.structured_resume = structured_resume.model_dump()
        db.commit()

        # Step 2: Crawl / Cache JDs
        task.status = TaskStatus.CRAWLING
        db.commit()

        from gap.services.crawl_service import get_matching_jds

        cached_jds = get_matching_jds(
            keywords=task.keywords,
            city=task.city,
            city_code=task.city_code,
            db=db,
        )

        # Step 3: Analyze Gaps
        task.status = TaskStatus.ANALYZING
        db.commit()

        from gap.services.gap_analyzer import analyze_gaps

        report_data = analyze_gaps(resume=structured_resume, jds=cached_jds)

        # Step 4: Save Report
        report = GapReport(
            task_id=task.id,
            overall_match_score=report_data["overall_match_score"],
            skill_gap=report_data["skill_gap"],
            experience_gap=report_data["experience_gap"],
            education_gap=report_data["education_gap"],
            salary_positioning=report_data["salary_positioning"],
            market_summary=report_data["market_summary"],
            recommendations=report_data["recommendations"],
            narrative_report=report_data["narrative_report"],
        )
        db.add(report)
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.utcnow()
        db.commit()

    except Exception as exc:
        db.rollback()
        task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
        if task:
            task.status = TaskStatus.FAILED
            task.error_message = str(exc)[:2000]
            db.commit()
        raise
    finally:
        db.close()
