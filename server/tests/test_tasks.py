from datetime import date
from decimal import Decimal

from app.auth import create_session, sign_session_cookie
from app.models import Channel, Task, User


async def _signin(db) -> tuple[User, dict[str, str]]:
    user = User(email="me@example.com", name="Me")
    db.add(user)
    await db.flush()
    session = await create_session(db, user.id)
    cookie = sign_session_cookie(session.id)
    await db.commit()
    return user, {"sunsama_session": cookie}


async def _make_channel(db, user_id) -> Channel:
    channel = Channel(user_id=user_id, name="Work", color="#aaaaaa")
    db.add(channel)
    await db.flush()
    return channel


async def test_list_tasks_by_date(client, db):
    user, cookies = await _signin(db)
    today = date.today()
    t1 = Task(user_id=user.id, title="A", planned_date=today, position=1)
    t2 = Task(user_id=user.id, title="B", planned_date=today, position=2)
    t3 = Task(user_id=user.id, title="C", planned_date=None)  # backlog
    db.add_all([t1, t2, t3])
    await db.commit()

    r = await client.get(f"/api/v1/tasks?date={today.isoformat()}", cookies=cookies)
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 2
    assert {item["title"] for item in items} == {"A", "B"}


async def test_list_backlog(client, db):
    user, cookies = await _signin(db)
    today = date.today()
    backlog = Task(user_id=user.id, title="Later", planned_date=None)
    today_task = Task(user_id=user.id, title="Now", planned_date=today)
    db.add_all([backlog, today_task])
    await db.commit()

    r = await client.get("/api/v1/tasks?backlog=1", cookies=cookies)
    assert r.status_code == 200
    assert [t["title"] for t in r.json()] == ["Later"]


async def test_list_backlog_filtered_by_channel(client, db):
    user, cookies = await _signin(db)
    channel = await _make_channel(db, user.id)
    in_channel = Task(user_id=user.id, title="In", planned_date=None, channel_id=channel.id)
    no_channel = Task(user_id=user.id, title="Out", planned_date=None)
    db.add_all([in_channel, no_channel])
    await db.commit()

    r = await client.get(f"/api/v1/tasks?backlog=1&channel_id={channel.id}", cookies=cookies)
    assert r.status_code == 200
    titles = [t["title"] for t in r.json()]
    assert titles == ["In"]


async def test_get_task_includes_subtasks(client, db):
    from app.models import Subtask
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="Parent", planned_date=date.today())
    db.add(task)
    await db.flush()
    db.add_all([
        Subtask(task_id=task.id, title="s1", position=1),
        Subtask(task_id=task.id, title="s2", position=2),
    ])
    await db.commit()

    r = await client.get(f"/api/v1/tasks/{task.id}", cookies=cookies)
    assert r.status_code == 200
    body = r.json()
    assert body["title"] == "Parent"
    assert len(body["subtasks"]) == 2


async def test_list_excludes_archived(client, db):
    from datetime import datetime, timezone as tz
    user, cookies = await _signin(db)
    today = date.today()
    live = Task(user_id=user.id, title="Live", planned_date=today)
    archived = Task(user_id=user.id, title="Gone", planned_date=today, archived_at=datetime.now(tz.utc))
    db.add_all([live, archived])
    await db.commit()

    r = await client.get(f"/api/v1/tasks?date={today.isoformat()}", cookies=cookies)
    titles = [t["title"] for t in r.json()]
    assert titles == ["Live"]


async def test_create_task_defaults_to_today(client, db):
    user, cookies = await _signin(db)
    r = await client.post("/api/v1/tasks", json={"title": "New thing"}, cookies=cookies)
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "New thing"
    assert body["planned_date"] == date.today().isoformat()
    assert body["channel_id"] is None
    assert body["completed_at"] is None


async def test_create_task_to_backlog(client, db):
    user, cookies = await _signin(db)
    r = await client.post("/api/v1/tasks", json={"title": "Later", "planned_date": "backlog"}, cookies=cookies)
    assert r.status_code == 201
    assert r.json()["planned_date"] is None


async def test_patch_task(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="Old", planned_date=date.today())
    db.add(task)
    await db.commit()

    r = await client.patch(f"/api/v1/tasks/{task.id}", json={"title": "New", "estimated_minutes": 30}, cookies=cookies)
    assert r.status_code == 200
    body = r.json()
    assert body["title"] == "New"
    assert body["estimated_minutes"] == 30


async def test_complete_and_uncomplete(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="Do", planned_date=date.today())
    db.add(task)
    await db.commit()

    r = await client.post(f"/api/v1/tasks/{task.id}/complete", cookies=cookies)
    assert r.status_code == 200
    assert r.json()["completed_at"] is not None

    r = await client.post(f"/api/v1/tasks/{task.id}/complete", cookies=cookies)
    assert r.status_code == 200
    assert r.json()["completed_at"] is None  # toggled


async def test_archive_task(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="Old", planned_date=date.today())
    db.add(task)
    await db.commit()

    r = await client.post(f"/api/v1/tasks/{task.id}/archive", cookies=cookies)
    assert r.status_code == 200
    assert r.json()["archived_at"] is not None
    # Subsequent list should exclude it
    listing = await client.get(f"/api/v1/tasks?date={date.today().isoformat()}", cookies=cookies)
    assert listing.json() == []


async def test_move_task_to_backlog(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="X", planned_date=date.today())
    db.add(task)
    await db.commit()

    r = await client.post(f"/api/v1/tasks/{task.id}/move", json={"planned_date": "backlog"}, cookies=cookies)
    assert r.status_code == 200
    assert r.json()["planned_date"] is None


async def test_move_task_to_specific_date(client, db):
    user, cookies = await _signin(db)
    task = Task(user_id=user.id, title="X", planned_date=None)
    db.add(task)
    await db.commit()

    target = "2026-07-01"
    r = await client.post(f"/api/v1/tasks/{task.id}/move", json={"planned_date": target}, cookies=cookies)
    assert r.status_code == 200
    assert r.json()["planned_date"] == target


async def test_reorder_tasks(client, db):
    user, cookies = await _signin(db)
    today = date.today()
    tasks = [Task(user_id=user.id, title=str(i), planned_date=today, position=Decimal(i)) for i in range(3)]
    db.add_all(tasks)
    await db.flush()
    ids = [str(t.id) for t in tasks]
    await db.commit()

    # Reverse the order
    reversed_ids = list(reversed(ids))
    r = await client.post(
        "/api/v1/tasks/reorder",
        json={"ids": reversed_ids, "context_date": today.isoformat()},
        cookies=cookies,
    )
    assert r.status_code == 204

    listing = await client.get(f"/api/v1/tasks?date={today.isoformat()}", cookies=cookies)
    items = listing.json()
    assert [item["id"] for item in items] == reversed_ids


async def test_reorder_backlog(client, db):
    user, cookies = await _signin(db)
    tasks = [Task(user_id=user.id, title=str(i), planned_date=None, position=Decimal(i)) for i in range(3)]
    db.add_all(tasks)
    await db.flush()
    ids = [str(t.id) for t in tasks]
    await db.commit()

    r = await client.post(
        "/api/v1/tasks/reorder",
        json={"ids": list(reversed(ids)), "context_date": "backlog"},
        cookies=cookies,
    )
    assert r.status_code == 204

    listing = await client.get("/api/v1/tasks?backlog=1", cookies=cookies)
    assert [item["id"] for item in listing.json()] == list(reversed(ids))
