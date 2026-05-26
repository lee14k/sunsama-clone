from datetime import date as date_type, datetime, timezone
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser
from app.models import Subtask, Task
from app.schemas import SubtaskOut, TaskCreate, TaskDetail, TaskMove, TaskOut, TaskReorder, TaskUpdate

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


async def _max_position_for_context(db: AsyncSession, user_id, planned_date: date_type | None) -> Decimal:
    stmt = select(Task.position).where(Task.user_id == user_id)
    if planned_date is None:
        stmt = stmt.where(Task.planned_date.is_(None))
    else:
        stmt = stmt.where(Task.planned_date == planned_date)
    stmt = stmt.order_by(Task.position.desc()).limit(1)
    row = (await db.execute(stmt)).scalar_one_or_none()
    return (row or Decimal("0")) + Decimal("1")


def _resolve_planned_date(value) -> date_type | None:
    if value is None:
        return None
    if value == "today":
        return date_type.today()
    if value == "backlog":
        return None
    return value  # already a date


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TaskOut:
    planned_date = _resolve_planned_date(payload.planned_date)
    position = await _max_position_for_context(db, user.id, planned_date)
    task = Task(
        user_id=user.id,
        title=payload.title,
        notes=payload.notes,
        channel_id=payload.channel_id,
        estimated_minutes=payload.estimated_minutes,
        planned_date=planned_date,
        position=position,
    )
    db.add(task)
    await db.flush()
    await db.commit()
    return TaskOut.model_validate(task)


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: UUID,
    payload: TaskUpdate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TaskOut:
    task = await db.get(Task, task_id)
    if task is None or task.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    # Use model_fields_set to distinguish explicit null (clear) from omission.
    fields = payload.model_fields_set
    if "title" in fields and payload.title is not None:
        task.title = payload.title
    if "notes" in fields and payload.notes is not None:
        task.notes = payload.notes
    if "estimated_minutes" in fields:
        task.estimated_minutes = payload.estimated_minutes
    if "channel_id" in fields:
        task.channel_id = payload.channel_id
    await db.flush()
    await db.commit()
    return TaskOut.model_validate(task)


@router.post("/{task_id}/complete", response_model=TaskOut)
async def toggle_complete(
    task_id: UUID,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TaskOut:
    task = await db.get(Task, task_id)
    if task is None or task.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    task.completed_at = None if task.completed_at else datetime.now(timezone.utc)
    await db.flush()
    await db.commit()
    return TaskOut.model_validate(task)


@router.post("/{task_id}/archive", response_model=TaskOut)
async def archive_task(
    task_id: UUID,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TaskOut:
    task = await db.get(Task, task_id)
    if task is None or task.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    task.archived_at = datetime.now(timezone.utc)
    await db.flush()
    await db.commit()
    return TaskOut.model_validate(task)


@router.post("/reorder", status_code=status.HTTP_204_NO_CONTENT)
async def reorder_tasks(
    payload: TaskReorder,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    stmt = select(Task).where(Task.user_id == user.id, Task.id.in_(payload.ids))
    rows = {t.id: t for t in (await db.execute(stmt)).scalars().all()}
    if len(rows) != len(payload.ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Task not found")
    context_date = _resolve_planned_date(payload.context_date)
    for index, task_id in enumerate(payload.ids):
        task = rows[task_id]
        # Reject reorder spanning contexts — caller should have moved first.
        if task.planned_date != context_date:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Task not in stated context")
        task.position = Decimal(index)
    await db.flush()
    await db.commit()


@router.post("/{task_id}/move", response_model=TaskOut)
async def move_task(
    task_id: UUID,
    payload: TaskMove,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TaskOut:
    task = await db.get(Task, task_id)
    if task is None or task.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    new_date = _resolve_planned_date(payload.planned_date)
    task.planned_date = new_date
    task.position = (
        payload.position
        if payload.position is not None
        else await _max_position_for_context(db, user.id, new_date)
    )
    await db.flush()
    await db.commit()
    return TaskOut.model_validate(task)
