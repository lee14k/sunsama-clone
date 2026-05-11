from datetime import date
from decimal import Decimal

from app.auth import create_session, sign_session_cookie
from app.models import Subtask, Task, User


async def _signin_with_task(db) -> tuple[User, Task, dict[str, str]]:
    user = User(email="me@example.com", name="Me")
    db.add(user)
    await db.flush()
    task = Task(user_id=user.id, title="Parent", planned_date=date.today())
    db.add(task)
    await db.flush()
    session = await create_session(db, user.id)
    cookie = sign_session_cookie(session.id)
    await db.commit()
    return user, task, {"sunsama_session": cookie}


async def test_create_subtask(client, db):
    user, task, cookies = await _signin_with_task(db)
    r = await client.post(f"/api/v1/tasks/{task.id}/subtasks", json={"title": "step 1"}, cookies=cookies)
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "step 1"
    assert body["completed"] is False


async def test_patch_subtask(client, db):
    user, task, cookies = await _signin_with_task(db)
    sub = Subtask(task_id=task.id, title="x", position=Decimal(1))
    db.add(sub)
    await db.commit()

    r = await client.patch(f"/api/v1/subtasks/{sub.id}", json={"completed": True, "title": "done"}, cookies=cookies)
    assert r.status_code == 200
    assert r.json()["completed"] is True
    assert r.json()["title"] == "done"


async def test_delete_subtask(client, db):
    user, task, cookies = await _signin_with_task(db)
    sub = Subtask(task_id=task.id, title="x", position=Decimal(1))
    db.add(sub)
    await db.commit()

    r = await client.delete(f"/api/v1/subtasks/{sub.id}", cookies=cookies)
    assert r.status_code == 204

    # Fetching task should show no subtasks
    r = await client.get(f"/api/v1/tasks/{task.id}", cookies=cookies)
    assert r.json()["subtasks"] == []


async def test_reorder_subtasks(client, db):
    user, task, cookies = await _signin_with_task(db)
    subs = [Subtask(task_id=task.id, title=str(i), position=Decimal(i)) for i in range(3)]
    db.add_all(subs)
    await db.flush()
    ids = [str(s.id) for s in subs]
    await db.commit()

    r = await client.post(
        f"/api/v1/tasks/{task.id}/subtasks/reorder",
        json={"ids": list(reversed(ids))},
        cookies=cookies,
    )
    assert r.status_code == 204

    detail = await client.get(f"/api/v1/tasks/{task.id}", cookies=cookies)
    actual = [s["id"] for s in detail.json()["subtasks"]]
    assert actual == list(reversed(ids))


async def test_subtask_isolation_via_task_ownership(client, db):
    user, task, cookies = await _signin_with_task(db)
    # Try to attach a subtask to someone else's task
    other = User(email="other@example.com", name="Other")
    db.add(other)
    await db.flush()
    other_task = Task(user_id=other.id, title="Other", planned_date=date.today())
    db.add(other_task)
    await db.commit()

    r = await client.post(f"/api/v1/tasks/{other_task.id}/subtasks", json={"title": "spy"}, cookies=cookies)
    assert r.status_code == 404
