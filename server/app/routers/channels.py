from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser
from app.models import Channel
from app.schemas import ChannelCreate, ChannelOut, ChannelReorder, ChannelUpdate

router = APIRouter(prefix="/api/v1/channels", tags=["channels"])


async def _max_position(db: AsyncSession, user_id) -> Decimal:
    stmt = select(Channel.position).where(Channel.user_id == user_id).order_by(Channel.position.desc()).limit(1)
    row = (await db.execute(stmt)).scalar_one_or_none()
    return (row or Decimal("0")) + Decimal("1")


@router.get("", response_model=list[ChannelOut])
async def list_channels(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ChannelOut]:
    stmt = (
        select(Channel)
        .where(Channel.user_id == user.id, Channel.archived_at.is_(None))
        .order_by(Channel.position)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [ChannelOut.model_validate(c) for c in rows]


@router.post("", response_model=ChannelOut, status_code=status.HTTP_201_CREATED)
async def create_channel(
    payload: ChannelCreate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ChannelOut:
    position = payload.position if payload.position is not None else await _max_position(db, user.id)
    channel = Channel(user_id=user.id, name=payload.name, color=payload.color, position=position)
    db.add(channel)
    await db.flush()
    await db.commit()
    return ChannelOut.model_validate(channel)


@router.patch("/{channel_id}", response_model=ChannelOut)
async def update_channel(
    channel_id: UUID,
    payload: ChannelUpdate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ChannelOut:
    channel = await db.get(Channel, channel_id)
    if channel is None or channel.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    if payload.name is not None:
        channel.name = payload.name
    if payload.color is not None:
        channel.color = payload.color
    if payload.position is not None:
        channel.position = payload.position
    if payload.archived is not None:
        channel.archived_at = datetime.now(timezone.utc) if payload.archived else None
    await db.flush()
    await db.commit()
    return ChannelOut.model_validate(channel)


@router.post("/reorder", status_code=status.HTTP_204_NO_CONTENT)
async def reorder_channels(
    payload: ChannelReorder,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    stmt = select(Channel).where(Channel.user_id == user.id, Channel.id.in_(payload.ids))
    rows = {c.id: c for c in (await db.execute(stmt)).scalars().all()}
    if len(rows) != len(payload.ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Channel not found")
    for index, channel_id in enumerate(payload.ids):
        rows[channel_id].position = Decimal(index)
    await db.flush()
    await db.commit()
