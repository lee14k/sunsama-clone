from datetime import datetime, timezone
from typing import Annotated

from authlib.integrations.starlette_client import OAuth, OAuthError
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import create_session, sign_session_cookie
from app.db import get_db
from app.models import User
from app.settings import get_settings

router = APIRouter(prefix="/auth", tags=["auth"])

_oauth = OAuth()
_oauth.register(
    name="google",
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)


def _client():
    settings = get_settings()
    _oauth.google.client_id = settings.google_client_id
    _oauth.google.client_secret = settings.google_client_secret
    return _oauth.google


@router.get("/google/login")
async def google_login(request: Request) -> RedirectResponse:
    settings = get_settings()
    redirect_uri = f"{request.base_url}auth/google/callback".rstrip("/")
    return await _client().authorize_redirect(request, redirect_uri)


@router.get("/google/callback")
async def google_callback(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RedirectResponse:
    settings = get_settings()
    try:
        token = await _client().authorize_access_token(request)
    except OAuthError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=f"OAuth error: {e.error}") from e

    userinfo = token.get("userinfo")
    if not userinfo or "email" not in userinfo:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="No email in OAuth response")

    email = userinfo["email"].lower()
    if settings.allowed_email and email != settings.allowed_email.lower():
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Email not allowed")

    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        user = User(
            email=email,
            name=userinfo.get("name"),
            picture_url=userinfo.get("picture"),
        )
        db.add(user)
        await db.flush()
    user.last_login_at = datetime.now(timezone.utc)
    await db.flush()

    session = await create_session(db, user.id)
    cookie_value = sign_session_cookie(session.id)
    await db.commit()

    response = RedirectResponse(url=settings.app_url, status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=cookie_value,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        max_age=settings.session_lifetime_days * 24 * 3600,
    )
    return response


@router.post("/logout")
async def logout(request: Request, db: Annotated[AsyncSession, Depends(get_db)]) -> JSONResponse:
    settings = get_settings()
    cookie = request.cookies.get(settings.session_cookie_name)
    if cookie:
        from app.auth import unsign_session_cookie
        from app.models import Session as SessionModel

        session_id = unsign_session_cookie(cookie)
        if session_id is not None:
            session = await db.get(SessionModel, session_id)
            if session is not None:
                await db.delete(session)
                await db.commit()

    response = JSONResponse({"status": "logged_out"})
    response.delete_cookie(
        key=settings.session_cookie_name,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
    )
    return response
