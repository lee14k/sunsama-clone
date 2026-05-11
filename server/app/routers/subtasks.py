from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser
from app.models import Subtask, Task
from app.schemas import SubtaskCreate, SubtaskOut, SubtaskReorder, SubtaskUpdate

router = APIRouter(prefix="/api/v1", tags=["subtasks"])


async def _own_task(db: AsyncSession, task_id: UUID, user_id) -> Task:
    task = await db.get(Task, task_id)
    if task is None or task.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    return task


@router.post("/tasks/{task_id}/subtasks", response_model=SubtaskOut, status_code=status.HTTP_201_CREATED)
async def create_subtask(
    task_id: UUID,
    payload: SubtaskCreate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SubtaskOut:
    task = await _own_task(db, task_id, user.id)
    # Position: append at end
    stmt = select(Subtask.position).where(Subtask.task_id == task.id).order_by(Subtask.position.desc()).limit(1)
    max_pos = (await db.execute(stmt)).scalar_one_or_none() or Decimal("0")
    sub = Subtask(task_id=task.id, title=payload.title, position=max_pos + Decimal("1"))
    db.add(sub)
    await db.flush()
    await db.commit()
    return SubtaskOut.model_validate(sub)


@router.patch("/subtasks/{subtask_id}", response_model=SubtaskOut)
async def update_subtask(
    subtask_id: UUID,
    payload: SubtaskUpdate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SubtaskOut:
    sub = await db.get(Subtask, subtask_id)
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    await _own_task(db, sub.task_id, user.id)
    if payload.title is not None:
        sub.title = payload.title
    if payload.completed is not None:
        sub.completed = payload.completed
    if payload.position is not None:
        sub.position = payload.position
    await db.flush()
    await db.commit()
    return SubtaskOut.model_validate(sub)


@router.delete("/subtasks/{subtask_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subtask(
    subtask_id: UUID,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    sub = await db.get(Subtask, subtask_id)
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    await _own_task(db, sub.task_id, user.id)
    await db.delete(sub)
    await db.commit()


@router.post("/tasks/{task_id}/subtasks/reorder", status_code=status.HTTP_204_NO_CONTENT)
async def reorder_subtasks(
    task_id: UUID,
    payload: SubtaskReorder,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    await _own_task(db, task_id, user.id)
    stmt = select(Subtask).where(Subtask.task_id == task_id, Subtask.id.in_(payload.ids))
    rows = {s.id: s for s in (await db.execute(stmt)).scalars().all()}
    if len(rows) != len(payload.ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Subtask not found")
    for index, subtask_id in enumerate(payload.ids):
        rows[subtask_id].position = Decimal(index)
    await db.flush()
    await db.commit()
