from datetime import datetime, time
from uuid import UUID

from sqlalchemy import Boolean, DateTime, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_pk


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[UUID] = uuid_pk()
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    name: Mapped[str | None] = mapped_column(String, nullable=True)
    picture_url: Mapped[str | None] = mapped_column(String, nullable=True)
    allowed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # User settings
    working_hours_start: Mapped[time] = mapped_column(Time, nullable=False, default=time(9, 0))
    working_hours_end: Mapped[time] = mapped_column(Time, nullable=False, default=time(17, 0))
    theme: Mapped[str] = mapped_column(String, nullable=False, default="light")  # "light" | "dark"
