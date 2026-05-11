from app.auth import create_session, sign_session_cookie
from app.models import User


async def _signin(db) -> dict[str, str]:
    user = User(email="me@example.com", name="Me")
    db.add(user)
    await db.flush()
    session = await create_session(db, user.id)
    cookie = sign_session_cookie(session.id)
    await db.commit()
    return {"sunsama_session": cookie}


async def test_create_channel(client, db):
    cookies = await _signin(db)
    r = await client.post("/api/v1/channels", json={"name": "Work", "color": "#d8c8a8"}, cookies=cookies)
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Work"
    assert body["color"] == "#d8c8a8"
    assert body["archived_at"] is None


async def test_list_channels_excludes_archived(client, db):
    cookies = await _signin(db)
    a = (await client.post("/api/v1/channels", json={"name": "A", "color": "#aaaaaa"}, cookies=cookies)).json()
    b = (await client.post("/api/v1/channels", json={"name": "B", "color": "#bbbbbb"}, cookies=cookies)).json()
    # archive b
    r = await client.patch(f"/api/v1/channels/{b['id']}", json={"archived": True}, cookies=cookies)
    assert r.status_code == 200
    listing = await client.get("/api/v1/channels", cookies=cookies)
    items = listing.json()
    assert len(items) == 1
    assert items[0]["id"] == a["id"]


async def test_update_channel(client, db):
    cookies = await _signin(db)
    created = (await client.post("/api/v1/channels", json={"name": "Work", "color": "#aaaaaa"}, cookies=cookies)).json()
    r = await client.patch(f"/api/v1/channels/{created['id']}", json={"name": "Deep Work", "color": "#bbbbbb"}, cookies=cookies)
    assert r.status_code == 200
    assert r.json()["name"] == "Deep Work"
    assert r.json()["color"] == "#bbbbbb"


async def test_invalid_color_rejected(client, db):
    cookies = await _signin(db)
    r = await client.post("/api/v1/channels", json={"name": "X", "color": "not-a-color"}, cookies=cookies)
    assert r.status_code == 422


async def test_channel_isolation_between_users(client, db):
    # User A
    cookies_a = await _signin(db)
    created = (await client.post("/api/v1/channels", json={"name": "A", "color": "#aaaaaa"}, cookies=cookies_a)).json()
    # User B (different user via direct DB)
    other = User(email="other@example.com", name="Other")
    db.add(other)
    await db.flush()
    session = await create_session(db, other.id)
    cookie_b = sign_session_cookie(session.id)
    await db.commit()
    cookies_b = {"sunsama_session": cookie_b}
    # B's list is empty
    items = (await client.get("/api/v1/channels", cookies=cookies_b)).json()
    assert items == []
    # B cannot patch A's channel
    r = await client.patch(f"/api/v1/channels/{created['id']}", json={"name": "Hijack"}, cookies=cookies_b)
    assert r.status_code == 404
