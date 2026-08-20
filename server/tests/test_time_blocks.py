from datetime import date, datetime, time, timedelta, timezone

from app.auth import create_session, sign_session_cookie
from app.models import Task, User


async def _signin(db) -> tuple[User, dict[str, str]]:
    user = User(email="me@example.com", name="Me")
    db.add(user)
    await db.flush()
    session = await create_session(db, user.id)
    cookie = sign_session_cookie(session.id)
    await db.commit()
    return user, {"sunsama_session": cookie}


def _iso(dt: datetime) -> str:
    return dt.isoformat()


async def test_create_block_with_task(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="Draft", planned_date=date.today())
    db.add(task)
    await db.commit()

    start = datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)
    end = start + timedelta(minutes=45)
    r = await client.post(
        "/api/v1/time-blocks",
        json={"task_id": str(task.id), "start_at": _iso(start), "end_at": _iso(end)},
        cookies=cookies,
    )
    assert r.status_code == 201
    body = r.json()
    assert body["task_id"] == str(task.id)
    assert body["start_at"].startswith("2026-07-01T10:00")
    assert body["title"] is None


async def test_create_ad_hoc_block_requires_title(client, db):
    user, cookies = await _signin(db)
    start = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
    end = start + timedelta(minutes=30)
    # No task_id, no title → 422
    r = await client.post(
        "/api/v1/time-blocks",
        json={"start_at": _iso(start), "end_at": _iso(end)},
        cookies=cookies,
    )
    assert r.status_code == 422
    # With title → 201
    r = await client.post(
        "/api/v1/time-blocks",
        json={"title": "Lunch", "start_at": _iso(start), "end_at": _iso(end)},
        cookies=cookies,
    )
    assert r.status_code == 201
    assert r.json()["title"] == "Lunch"


async def test_create_block_rejects_invalid_range(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="X", planned_date=date.today())
    db.add(task)
    await db.commit()
    start = datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)
    r = await client.post(
        "/api/v1/time-blocks",
        json={"task_id": str(task.id), "start_at": _iso(start), "end_at": _iso(start)},
        cookies=cookies,
    )
    assert r.status_code == 422


async def test_list_blocks_by_range(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="X", planned_date=date.today())
    db.add(task)
    await db.commit()

    d1 = datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)
    d2 = datetime(2026, 7, 2, 10, 0, tzinfo=timezone.utc)
    for s in (d1, d2):
        await client.post(
            "/api/v1/time-blocks",
            json={"task_id": str(task.id), "start_at": _iso(s), "end_at": _iso(s + timedelta(minutes=30))},
            cookies=cookies,
        )

    r = await client.get(
        "/api/v1/time-blocks",
        params={"from": "2026-07-01T00:00:00Z", "to": "2026-07-02T00:00:00Z"},
        cookies=cookies,
    )
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 1
    assert items[0]["start_at"].startswith("2026-07-01")


async def test_list_blocks_honors_non_midnight_window(client, db):
    """The listing window must be honored exactly, not snapped to a UTC calendar day."""
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="X", planned_date=date.today())
    db.add(task)
    await db.commit()

    # Just before the window (should be excluded).
    before = datetime(2026, 7, 1, 4, 0, tzinfo=timezone.utc)
    # Inside the window, in the "next" UTC calendar day (should be included).
    inside = datetime(2026, 7, 2, 1, 0, tzinfo=timezone.utc)
    for s in (before, inside):
        r = await client.post(
            "/api/v1/time-blocks",
            json={"task_id": str(task.id), "start_at": _iso(s), "end_at": _iso(s + timedelta(minutes=30))},
            cookies=cookies,
        )
        assert r.status_code == 201

    r = await client.get(
        "/api/v1/time-blocks",
        params={"from": "2026-07-01T05:00:00Z", "to": "2026-07-02T05:00:00Z"},
        cookies=cookies,
    )
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 1
    assert items[0]["start_at"].startswith("2026-07-02T01:00")


async def test_patch_block(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="X", planned_date=date.today())
    db.add(task)
    await db.commit()

    start = datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)
    end = start + timedelta(minutes=30)
    created = (await client.post(
        "/api/v1/time-blocks",
        json={"task_id": str(task.id), "start_at": _iso(start), "end_at": _iso(end)},
        cookies=cookies,
    )).json()

    new_end = start + timedelta(minutes=60)
    r = await client.patch(
        f"/api/v1/time-blocks/{created['id']}",
        json={"end_at": _iso(new_end)},
        cookies=cookies,
    )
    assert r.status_code == 200
    assert r.json()["end_at"].startswith("2026-07-01T11:00")


async def test_delete_block(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="X", planned_date=date.today())
    db.add(task)
    await db.commit()

    start = datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)
    created = (await client.post(
        "/api/v1/time-blocks",
        json={"task_id": str(task.id), "start_at": _iso(start), "end_at": _iso(start + timedelta(minutes=30))},
        cookies=cookies,
    )).json()

    r = await client.delete(f"/api/v1/time-blocks/{created['id']}", cookies=cookies)
    assert r.status_code == 204

    listing = await client.get(
        "/api/v1/time-blocks",
        params={"from": "2026-07-01T00:00:00Z", "to": "2026-07-02T00:00:00Z"},
        cookies=cookies,
    )
    assert listing.json() == []


async def test_block_isolation_between_users(client, db):
    user, cookies = await _signin(db)
    other = User(email="other@example.com", name="Other")
    db.add(other)
    await db.flush()
    other_session = await create_session(db, other.id)
    other_cookie = sign_session_cookie(other_session.id)
    await db.commit()

    task = Task(user_id=user.id, title="X", planned_date=date.today())
    db.add(task)
    await db.commit()

    start = datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)
    created = (await client.post(
        "/api/v1/time-blocks",
        json={"task_id": str(task.id), "start_at": _iso(start), "end_at": _iso(start + timedelta(minutes=30))},
        cookies=cookies,
    )).json()

    r = await client.patch(
        f"/api/v1/time-blocks/{created['id']}",
        json={"title": "hijack"},
        cookies={"sunsama_session": other_cookie},
    )
    assert r.status_code == 404
