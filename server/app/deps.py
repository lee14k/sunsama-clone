from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import lookup_user_by_bearer, lookup_user_by_session_cookie
from app.db import get_db
from app.models import User
from app.settings import get_settings


async def get_current_user(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    settings = get_settings()
    user: User | None = None

    cookie = request.cookies.get(settings.session_cookie_name)
    if cookie:
        user = await lookup_user_by_session_cookie(db, cookie)

    if user is None:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1].strip()
            user = await lookup_user_by_bearer(db, token)

    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    # Defense in depth: even if a session/token exists, reject revoked users.
    if not user.allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not allowed")

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
