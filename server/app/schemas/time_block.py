from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TimeBlockBase(BaseModel):
    task_id: UUID | None = None
    title: str | None = Field(default=None, max_length=200)
    start_at: datetime
    end_at: datetime

    @model_validator(mode="after")
    def _check_order(self):
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be after start_at")
        if self.task_id is None and not (self.title and self.title.strip()):
            raise ValueError("title is required when task_id is null")
        return self


class TimeBlockCreate(TimeBlockBase):
    pass


class TimeBlockUpdate(BaseModel):
    task_id: UUID | None = None
    title: str | None = Field(default=None, max_length=200)
    start_at: datetime | None = None
    end_at: datetime | None = None


class TimeBlockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    task_id: UUID | None
    title: str | None
    start_at: datetime
    end_at: datetime
    created_at: datetime
