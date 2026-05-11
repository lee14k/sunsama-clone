from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.subtask import SubtaskOut


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    notes: str = ""
    channel_id: UUID | None = None
    estimated_minutes: int | None = Field(default=None, ge=0)
    # planned_date: omit for backlog; "today" for current date; ISO date for specific day.
    planned_date: date | Literal["today", "backlog"] | None = "today"


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    notes: str | None = None
    channel_id: UUID | None = None
    estimated_minutes: int | None = Field(default=None, ge=0)


class TaskMove(BaseModel):
    planned_date: date | Literal["backlog"] | None = None  # required at runtime
    position: Decimal | None = None


class TaskReorder(BaseModel):
    ids: list[UUID] = Field(min_length=1)
    # Context disambiguates which list this ordering applies to.
    context_date: date | Literal["backlog"]


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    channel_id: UUID | None
    title: str
    notes: str
    estimated_minutes: int | None
    planned_date: date | None
    position: Decimal
    completed_at: datetime | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime


class TaskDetail(TaskOut):
    subtasks: list[SubtaskOut] = []
