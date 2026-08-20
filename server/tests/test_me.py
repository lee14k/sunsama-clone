from app.auth import create_session, sign_session_cookie
from app.models import User


async def test_me_unauthenticated_returns_401(client):
    response = await client.get("/api/v1/me")
    assert response.status_code == 401


async def test_me_authenticated_returns_user(client, db):
    user = User(email="me@example.com", name="Me")
    db.add(user)
    await db.flush()
    session = await create_session(db, user.id)
    cookie_value = sign_session_cookie(session.id)
    await db.commit()

    response = await client.get(
        "/api/v1/me",
        cookies={"sunsama_session": cookie_value},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "me@example.com"
    assert body["name"] == "Me"


async def test_patch_me_updates_settings(client, db):
    user = User(email="me@example.com", name="Me")
    db.add(user)
    await db.flush()
    session = await create_session(db, user.id)
    cookie_value = sign_session_cookie(session.id)
    await db.commit()

    r = await client.patch(
        "/api/v1/me",
        json={"working_hours_start": "08:00:00", "working_hours_end": "18:30:00", "theme": "dark"},
        cookies={"sunsama_session": cookie_value},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["working_hours_start"] == "08:00:00"
    assert body["working_hours_end"] == "18:30:00"
    assert body["theme"] == "dark"


async def test_patch_me_rejects_invalid_theme(client, db):
    user = User(email="me@example.com", name="Me")
    db.add(user)
    await db.flush()
    session = await create_session(db, user.id)
    cookie_value = sign_session_cookie(session.id)
    await db.commit()

    r = await client.patch(
        "/api/v1/me",
        json={"theme": "neon"},
        cookies={"sunsama_session": cookie_value},
    )
    assert r.status_code == 422
