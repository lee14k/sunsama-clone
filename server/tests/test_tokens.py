from app.auth import create_session, sign_session_cookie
from app.models import User


async def _signin(db) -> dict[str, str]:
    user = User(email="me@example.com", name="Me")
    db.add(user)
    await db.flush()
    session = await create_session(db, user.id)
    cookie_value = sign_session_cookie(session.id)
    await db.commit()
    return {"sunsama_session": cookie_value}


async def test_create_token_returns_plaintext_once(client, db):
    cookies = await _signin(db)
    r = await client.post("/api/v1/tokens", json={"name": "iPhone widget"}, cookies=cookies)
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "iPhone widget"
    assert body["token"].startswith("")  # any non-empty string
    assert len(body["token"]) > 20

    # Listing should not return plaintext
    r2 = await client.get("/api/v1/tokens", cookies=cookies)
    assert r2.status_code == 200
    items = r2.json()
    assert len(items) == 1
    assert "token" not in items[0]
    assert items[0]["name"] == "iPhone widget"


async def test_revoke_token(client, db):
    cookies = await _signin(db)
    create = await client.post("/api/v1/tokens", json={"name": "test"}, cookies=cookies)
    token_id = create.json()["id"]

    r = await client.delete(f"/api/v1/tokens/{token_id}", cookies=cookies)
    assert r.status_code == 204

    # Token row remains, but with revoked_at set; not returned in list
    r2 = await client.get("/api/v1/tokens", cookies=cookies)
    assert r2.status_code == 200
    assert r2.json() == []


async def test_token_can_authenticate_endpoints(client, db):
    cookies = await _signin(db)
    create = await client.post("/api/v1/tokens", json={"name": "widget"}, cookies=cookies)
    plaintext = create.json()["token"]

    # Use the bearer token, NOT the cookie
    r = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {plaintext}"})
    assert r.status_code == 200
    assert r.json()["email"] == "me@example.com"
