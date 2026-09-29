import uuid
from datetime import date, datetime, timedelta, timezone

from app.auth import create_session, sign_session_cookie
from app.models import FocusSession, Task, User


async def _signin_with_task(db) -> tuple[User, Task, dict[str, str]]:
    user = User(email="me@example.com", name="Me")
    db.add(user)
    await db.flush()
    task = Task(user_id=user.id, title="Deep work", planned_date=date.today())
    db.add(task)
    await db.flush()
    session = await create_session(db, user.id)
    cookie = sign_session_cookie(session.id)
    await db.commit()
    return user, task, {"sunsama_session": cookie}


async def test_active_is_null_initially(client, db):
    user, task, cookies = await _signin_with_task(db)
    r = await client.get("/api/v1/focus/active", cookies=cookies)
    assert r.status_code == 200
    assert r.json() is None


async def test_start_focus(client, db):
    user, task, cookies = await _signin_with_task(db)
    r = await client.post(
        "/api/v1/focus/start",
        json={"task_id": str(task.id), "target_minutes": 25},
        cookies=cookies,
    )
    assert r.status_code == 201
    body = r.json()
    assert body["task_id"] == str(task.id)
    assert body["target_minutes"] == 25
    assert body["ended_at"] is None

    # active reflects this
    active = await client.get("/api/v1/focus/active", cookies=cookies)
    assert active.json()["id"] == body["id"]


async def test_starting_new_focus_auto_stops_previous(client, db):
    user, task, cookies = await _signin_with_task(db)
    task2 = Task(user_id=user.id, title="Other", planned_date=date.today())
    db.add(task2)
    await db.commit()

    first = (await client.post(
        "/api/v1/focus/start",
        json={"task_id": str(task.id)},
        cookies=cookies,
    )).json()
    second = (await client.post(
        "/api/v1/focus/start",
        json={"task_id": str(task2.id)},
        cookies=cookies,
    )).json()
    assert first["id"] != second["id"]

    # The first should now be closed with reason="auto_stopped"
    listing = (await client.get(f"/api/v1/focus/sessions?task_id={task.id}", cookies=cookies)).json()
    closed = next(s for s in listing if s["id"] == first["id"])
    assert closed["ended_at"] is not None
    assert closed["reason"] == "auto_stopped"


async def test_stop_focus(client, db):
    user, task, cookies = await _signin_with_task(db)
    started = (await client.post(
        "/api/v1/focus/start",
        json={"task_id": str(task.id)},
        cookies=cookies,
    )).json()

    r = await client.post("/api/v1/focus/stop", cookies=cookies)
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == started["id"]
    assert body["ended_at"] is not None
    assert body["duration_seconds"] is not None
    assert body["reason"] == "stop"

    active = await client.get("/api/v1/focus/active", cookies=cookies)
    assert active.json() is None


async def test_pause_focus(client, db):
    user, task, cookies = await _signin_with_task(db)
    await client.post(
        "/api/v1/focus/start",
        json={"task_id": str(task.id)},
        cookies=cookies,
    )
    r = await client.post("/api/v1/focus/pause", cookies=cookies)
    assert r.status_code == 200
    assert r.json()["reason"] == "pause"


async def test_stop_without_active_returns_204_or_null(client, db):
    user, task, cookies = await _signin_with_task(db)
    r = await client.post("/api/v1/focus/stop", cookies=cookies)
    # Nothing to stop — return 200 with null body to keep client simple
    assert r.status_code == 200
    assert r.json() is None


async def test_list_sessions_for_task(client, db):
    user, task, cookies = await _signin_with_task(db)
    for _ in range(3):
        await client.post(
            "/api/v1/focus/start",
            json={"task_id": str(task.id)},
            cookies=cookies,
        )
    await client.post("/api/v1/focus/stop", cookies=cookies)

    r = await client.get(f"/api/v1/focus/sessions?task_id={task.id}", cookies=cookies)
    assert r.status_code == 200
    sessions = r.json()
    assert len(sessions) == 3
    # All but possibly one (the most recent) should have ended_at set
    assert sum(1 for s in sessions if s["ended_at"] is not None) >= 2


async def test_start_other_users_task_is_404(client, db):
    user, task, cookies = await _signin_with_task(db)
    other = User(email="other@example.com", name="Other")
    db.add(other)
    await db.flush()
    other_task = Task(user_id=other.id, title="Other", planned_date=date.today())
    db.add(other_task)
    await db.commit()

    r = await client.post(
        "/api/v1/focus/start",
        json={"task_id": str(other_task.id)},
        cookies=cookies,
    )
    assert r.status_code == 404


async def test_active_returns_old_session_for_orphan_recovery(client, db):
    user, task, cookies = await _signin_with_task(db)
    old_start = datetime.now(timezone.utc) - timedelta(hours=2)
    db.add(FocusSession(user_id=user.id, task_id=task.id, started_at=old_start))
    await db.commit()

    r = await client.get("/api/v1/focus/active", cookies=cookies)
    assert r.status_code == 200
    body = r.json()
    assert body is not None
    # Started >5 minutes ago — client uses this to decide whether to prompt
    started_at = datetime.fromisoformat(body["started_at"].replace("Z", "+00:00"))
    assert (datetime.now(timezone.utc) - started_at) > timedelta(minutes=5)


async def test_discard_session_deletes_row(client, db):
    user, task, cookies = await _signin_with_task(db)
    started = (await client.post(
        "/api/v1/focus/start",
        json={"task_id": str(task.id)},
        cookies=cookies,
    )).json()

    r = await client.delete(f"/api/v1/focus/sessions/{started['id']}", cookies=cookies)
    assert r.status_code == 204

    active = await client.get("/api/v1/focus/active", cookies=cookies)
    assert active.json() is None

    listing = await client.get(f"/api/v1/focus/sessions?task_id={task.id}", cookies=cookies)
    assert listing.json() == []


async def test_discard_other_users_session_is_404(client, db):
    user, task, cookies = await _signin_with_task(db)
    other = User(email="other@example.com", name="Other")
    db.add(other)
    await db.flush()
    other_task = Task(user_id=other.id, title="Other", planned_date=date.today())
    db.add(other_task)
    await db.flush()
    other_session = FocusSession(
        user_id=other.id,
        task_id=other_task.id,
        started_at=datetime.now(timezone.utc),
    )
    db.add(other_session)
    await db.commit()

    r = await client.delete(f"/api/v1/focus/sessions/{other_session.id}", cookies=cookies)
    assert r.status_code == 404


async def test_discard_missing_session_is_404(client, db):
    user, task, cookies = await _signin_with_task(db)
    r = await client.delete(f"/api/v1/focus/sessions/{uuid.uuid4()}", cookies=cookies)
    assert r.status_code == 404
