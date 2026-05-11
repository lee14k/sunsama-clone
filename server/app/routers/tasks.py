from datetime import date as date_type
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser
from app.models import Subtask, Task
from app.schemas import SubtaskOut, TaskDetail, TaskOut

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
async def list_tasks(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    date: date_type | None = Query(default=None),
    backlog: int = Query(default=0),
    channel_id: UUID | None = Query(default=None),
) -> list[TaskOut]:
    stmt = select(Task).where(Task.user_id == user.id, Task.archived_at.is_(None))
    if backlog:
        stmt = stmt.where(Task.planned_date.is_(None))
    elif date is not None:
        stmt = stmt.where(Task.planned_date == date)
    else:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Provide ?date=YYYY-MM-DD or ?backlog=1")

    if channel_id is not None:
        stmt = stmt.where(Task.channel_id == channel_id)

    stmt = stmt.order_by(Task.position)
    rows = (await db.execute(stmt)).scalars().all()
    return [TaskOut.model_validate(t) for t in rows]


@router.get("/{task_id}", response_model=TaskDetail)
async def get_task(
    task_id: UUID,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TaskDetail:
    stmt = select(Task).where(Task.id == task_id, Task.user_id == user.id)
    task = (await db.execute(stmt)).scalar_one_or_none()
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    sub_stmt = select(Subtask).where(Subtask.task_id == task.id).order_by(Subtask.position)
    subtasks = (await db.execute(sub_stmt)).scalars().all()
    return TaskDetail.model_validate(task).model_copy(
        update={"subtasks": [SubtaskOut.model_validate(s) for s in subtasks]}
    )
