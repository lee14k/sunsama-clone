from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import generate_api_token
from app.db import get_db
from app.deps import CurrentUser
from app.models import ApiToken
from app.schemas import ApiTokenCreate, ApiTokenCreated, ApiTokenOut

router = APIRouter(prefix="/api/v1/tokens", tags=["tokens"])


@router.get("", response_model=list[ApiTokenOut])
async def list_tokens(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ApiTokenOut]:
    stmt = (
        select(ApiToken)
        .where(ApiToken.user_id == user.id, ApiToken.revoked_at.is_(None))
        .order_by(ApiToken.created_at.desc())
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [ApiTokenOut.model_validate(t) for t in rows]


@router.post("", response_model=ApiTokenCreated, status_code=status.HTTP_201_CREATED)
async def create_token(
    payload: ApiTokenCreate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiTokenCreated:
    plaintext, token_hash = generate_api_token()
    token = ApiToken(user_id=user.id, name=payload.name, token_hash=token_hash)
    db.add(token)
    await db.flush()
    await db.commit()
    return ApiTokenCreated(
        id=token.id,
        name=token.name,
        last_used_at=token.last_used_at,
        created_at=token.created_at,
        revoked_at=token.revoked_at,
        token=plaintext,
    )


@router.delete("/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_token(
    token_id: UUID,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    token = await db.get(ApiToken, token_id)
    if token is None or token.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    token.revoked_at = datetime.now(timezone.utc)
    await db.flush()
    await db.commit()
