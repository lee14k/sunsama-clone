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
