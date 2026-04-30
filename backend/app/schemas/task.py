from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel

from ..models.task import TaskStatus, TaskType


class TaskResponse(BaseModel):
    id: int
    campaign_id: int
    lead_id: Optional[int]
    type: TaskType
    status: TaskStatus
    chunk_id: int
    payload: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskUpdate(BaseModel):
    status: TaskStatus
    error_message: Optional[str] = None


class HeartbeatRequest(BaseModel):
    campaign_id: Optional[int] = None
    current_chunk: Optional[int] = None
    tasks_completed_today: Optional[int] = None


class PendingTasksResponse(BaseModel):
    tasks: list[TaskResponse]
    campaign_id: Optional[int]
    chunk_id: Optional[int]
    pause_minutes: int
