from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser
from app.models import FocusSession, Task
from app.schemas import FocusOut, FocusStartRequest

router = APIRouter(prefix="/api/v1/focus", tags=["focus"])


async def _active(db: AsyncSession, user_id) -> FocusSession | None:
    stmt = (
        select(FocusSession)
        .where(FocusSession.user_id == user_id, FocusSession.ended_at.is_(None))
        .order_by(FocusSession.started_at.desc())
        .limit(1)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


def _close(session: FocusSession, reason: str) -> None:
    ended = datetime.now(timezone.utc)
    session.ended_at = ended
    started = session.started_at
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    session.duration_seconds = max(0, int((ended - started).total_seconds()))
    session.reason = reason


@router.get("/active", response_model=FocusOut | None)
async def get_active(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FocusOut | None:
    session = await _active(db, user.id)
    return FocusOut.model_validate(session) if session else None


@router.post("/start", response_model=FocusOut, status_code=status.HTTP_201_CREATED)
async def start_focus(
    payload: FocusStartRequest,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FocusOut:
    task = await db.get(Task, payload.task_id)
    if task is None or task.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Task not found")

    previous = await _active(db, user.id)
    if previous is not None:
        _close(previous, "auto_stopped")
        await db.flush()

    session = FocusSession(
        user_id=user.id,
        task_id=payload.task_id,
        started_at=datetime.now(timezone.utc),
        target_minutes=payload.target_minutes,
    )
    db.add(session)
    await db.flush()
    await db.commit()
    return FocusOut.model_validate(session)


@router.post("/stop", response_model=FocusOut | None)
async def stop_focus(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FocusOut | None:
    session = await _active(db, user.id)
    if session is None:
        return None
    _close(session, "stop")
    await db.flush()
    await db.commit()
    return FocusOut.model_validate(session)


@router.post("/pause", response_model=FocusOut | None)
async def pause_focus(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FocusOut | None:
    session = await _active(db, user.id)
    if session is None:
        return None
    _close(session, "pause")
    await db.flush()
    await db.commit()
    return FocusOut.model_validate(session)


@router.get("/sessions", response_model=list[FocusOut])
async def list_sessions(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    task_id: UUID = Query(...),
) -> list[FocusOut]:
    task = await db.get(Task, task_id)
    if task is None or task.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Task not found")
    stmt = (
        select(FocusSession)
        .where(FocusSession.task_id == task_id, FocusSession.user_id == user.id)
        .order_by(FocusSession.started_at.desc())
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [FocusOut.model_validate(s) for s in rows]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def discard_session(
    session_id: UUID,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    session = await db.get(FocusSession, session_id)
    if session is None or session.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    await db.delete(session)
    await db.commit()
