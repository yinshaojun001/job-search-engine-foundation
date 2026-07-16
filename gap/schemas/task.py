from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from gap.models.task import TaskStatus


class TaskCreateResponse(BaseModel):
    task_id: UUID
    status: TaskStatus


class TaskStatusResponse(BaseModel):
    task_id: UUID
    status: TaskStatus
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}
