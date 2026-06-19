from datetime import datetime, time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    name: str | None
    picture_url: str | None
    last_login_at: datetime | None
    working_hours_start: time
    working_hours_end: time
    theme: str


class UserUpdate(BaseModel):
    working_hours_start: time | None = None
    working_hours_end: time | None = None
    theme: str | None = Field(default=None, pattern=r"^(light|dark)$")
