from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser
from app.schemas import UserOut, UserUpdate

router = APIRouter(prefix="/api/v1", tags=["me"])


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("/me", response_model=UserOut)
async def update_me(
    payload: UserUpdate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserOut:
    fields = payload.model_fields_set
    if "working_hours_start" in fields and payload.working_hours_start is not None:
        user.working_hours_start = payload.working_hours_start
    if "working_hours_end" in fields and payload.working_hours_end is not None:
        user.working_hours_end = payload.working_hours_end
    if "theme" in fields and payload.theme is not None:
        user.theme = payload.theme
    await db.flush()
    await db.commit()
    return UserOut.model_validate(user)
