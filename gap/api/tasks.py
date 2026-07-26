import os
import shutil
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from gap.config import settings
from gap.models.base import get_db
from gap.models.report import GapReport
from gap.models.task import AnalysisTask, TaskStatus
from gap.schemas.report import GapReportResponse
from gap.schemas.task import TaskCreateResponse, TaskStatusResponse
from gap.tasks.analysis import run_analysis_pipeline

router = APIRouter(tags=["tasks"])

CITY_CODES = {
    "北京": "101010100",
    "上海": "101020100",
    "深圳": "101280600",
    "杭州": "101210100",
    "广州": "101280100",
    "成都": "101270100",
}


@router.post("/tasks", response_model=TaskCreateResponse)
async def create_task(
    resume: UploadFile = File(...),
    keywords: str = Form(...),
    city: str = Form(default="上海"),
    db: Session = Depends(get_db),
):
    if not resume.filename:
        raise HTTPException(400, "No file uploaded")
    ext = resume.filename.rsplit(".", 1)[-1].lower()
    if ext not in ("pdf", "doc", "docx"):
        raise HTTPException(400, "Only PDF/Word files accepted")
    city_code = CITY_CODES.get(city)
    if not city_code:
        raise HTTPException(400, f"Unsupported city: {city}. Supported: {list(CITY_CODES.keys())}")

    os.makedirs(settings.upload_dir, exist_ok=True)
    task = AnalysisTask(
        keywords=[k.strip() for k in keywords.split(",") if k.strip()],
        city=city,
        city_code=city_code,
        resume_filename=resume.filename,
        resume_storage_path="",
    )
    db.add(task)
    db.flush()

    file_path = os.path.join(settings.upload_dir, f"{task.id}.{ext}")
    with open(file_path, "wb") as f:
        shutil.copyfileobj(resume.file, f)
    task.resume_storage_path = file_path
    db.commit()

    run_analysis_pipeline.delay(str(task.id))

    return TaskCreateResponse(task_id=task.id, status=task.status)


@router.get("/tasks/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: UUID, db: Session = Depends(get_db)):
    task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    return TaskStatusResponse(
        task_id=task.id,
        status=task.status,
        error_message=task.error_message,
        created_at=task.created_at,
        completed_at=task.completed_at,
    )


@router.get("/tasks/{task_id}/report", response_model=GapReportResponse)
async def get_report(task_id: UUID, db: Session = Depends(get_db)):
    task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if task.status != TaskStatus.COMPLETED:
        raise HTTPException(409, f"Task not completed yet. Status: {task.status.value}")
    report = db.query(GapReport).filter(GapReport.task_id == task_id).first()
    if not report:
        raise HTTPException(404, "Report not found")
    return GapReportResponse.model_validate(report)
