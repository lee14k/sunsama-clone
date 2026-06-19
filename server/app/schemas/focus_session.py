from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FocusStartRequest(BaseModel):
    task_id: UUID
    target_minutes: int | None = Field(default=None, ge=1, le=480)


class FocusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    task_id: UUID
    started_at: datetime
    ended_at: datetime | None
    duration_seconds: int | None
    target_minutes: int | None
    reason: str | None
