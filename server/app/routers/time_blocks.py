from datetime import date as date_type, datetime, time, timedelta, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser
from app.models import Task, TimeBlock
from app.schemas import TimeBlockCreate, TimeBlockOut, TimeBlockUpdate

router = APIRouter(prefix="/api/v1/time-blocks", tags=["time-blocks"])


async def _ensure_task_owned(db: AsyncSession, task_id: UUID | None, user_id) -> None:
    if task_id is None:
        return
    task = await db.get(Task, task_id)
    if task is None or task.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Task not found")


@router.get("", response_model=list[TimeBlockOut])
async def list_blocks(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    date: date_type = Query(...),
) -> list[TimeBlockOut]:
    day_start = datetime.combine(date, time.min, tzinfo=timezone.utc)
    next_day = day_start + timedelta(days=1)
    stmt = (
        select(TimeBlock)
        .where(TimeBlock.user_id == user.id, TimeBlock.start_at >= day_start, TimeBlock.start_at < next_day)
        .order_by(TimeBlock.start_at)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [TimeBlockOut.model_validate(b) for b in rows]


@router.post("", response_model=TimeBlockOut, status_code=status.HTTP_201_CREATED)
async def create_block(
    payload: TimeBlockCreate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TimeBlockOut:
    await _ensure_task_owned(db, payload.task_id, user.id)
    block = TimeBlock(
        user_id=user.id,
        task_id=payload.task_id,
        title=payload.title,
        start_at=payload.start_at,
        end_at=payload.end_at,
    )
    db.add(block)
    await db.flush()
    await db.commit()
    return TimeBlockOut.model_validate(block)


@router.patch("/{block_id}", response_model=TimeBlockOut)
async def update_block(
    block_id: UUID,
    payload: TimeBlockUpdate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TimeBlockOut:
    block = await db.get(TimeBlock, block_id)
    if block is None or block.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    fields = payload.model_fields_set
    if "task_id" in fields:
        await _ensure_task_owned(db, payload.task_id, user.id)
        block.task_id = payload.task_id
    if "title" in fields:
        block.title = payload.title
    if "start_at" in fields and payload.start_at is not None:
        block.start_at = payload.start_at
    if "end_at" in fields and payload.end_at is not None:
        block.end_at = payload.end_at
    if block.end_at <= block.start_at:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="end_at must be after start_at")
    if block.task_id is None and not (block.title and block.title.strip()):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="title is required when task_id is null")
    await db.flush()
    await db.commit()
    return TimeBlockOut.model_validate(block)


@router.delete("/{block_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_block(
    block_id: UUID,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    block = await db.get(TimeBlock, block_id)
    if block is None or block.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    await db.delete(block)
    await db.commit()
