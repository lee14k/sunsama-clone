from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


HEX_COLOR_PATTERN = r"^#[0-9a-fA-F]{6}$"


class ChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    color: str = Field(pattern=HEX_COLOR_PATTERN)
    position: Decimal | None = None


class ChannelUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    color: str | None = Field(default=None, pattern=HEX_COLOR_PATTERN)
    position: Decimal | None = None
    archived: bool | None = None  # set archived_at to now() or null


class ChannelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    color: str
    position: Decimal
    archived_at: datetime | None
    created_at: datetime


class ChannelReorder(BaseModel):
    ids: list[UUID] = Field(min_length=1)
