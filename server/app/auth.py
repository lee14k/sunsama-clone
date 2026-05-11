import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from itsdangerous import BadSignature, URLSafeSerializer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ApiToken, Session, User
from app.settings import get_settings

_ph = PasswordHasher()


def _serializer() -> URLSafeSerializer:
    return URLSafeSerializer(get_settings().session_secret, salt="session-cookie")


def sign_session_cookie(session_id: UUID) -> str:
    return _serializer().dumps(str(session_id))


def unsign_session_cookie(value: str) -> UUID | None:
    try:
        return UUID(_serializer().loads(value))
    except (BadSignature, ValueError):
        return None


async def create_session(db: AsyncSession, user_id: UUID) -> Session:
    settings = get_settings()
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.session_lifetime_days)
    session = Session(user_id=user_id, expires_at=expires_at)
    db.add(session)
    await db.flush()
    return session


async def lookup_user_by_session_cookie(db: AsyncSession, cookie_value: str) -> User | None:
    session_id = unsign_session_cookie(cookie_value)
    if session_id is None:
        return None
    now = datetime.now(timezone.utc)
    stmt = select(Session).where(Session.id == session_id, Session.expires_at > now)
    session = (await db.execute(stmt)).scalar_one_or_none()
    if session is None:
        return None
    return await db.get(User, session.user_id)


def generate_api_token() -> tuple[str, str]:
    """Returns (plaintext_token, argon2_hash)."""
    plaintext = secrets.token_urlsafe(32)
    return plaintext, _ph.hash(plaintext)


async def lookup_user_by_bearer(db: AsyncSession, plaintext: str) -> User | None:
    # Argon2 is intentionally slow; for a single-user app the token table is small.
    stmt = select(ApiToken).where(ApiToken.revoked_at.is_(None))
    rows = (await db.execute(stmt)).scalars().all()
    for token in rows:
        try:
            _ph.verify(token.token_hash, plaintext)
        except (VerifyMismatchError, InvalidHashError):
            continue
        token.last_used_at = datetime.now(timezone.utc)
        await db.flush()
        return await db.get(User, token.user_id)
    return None
