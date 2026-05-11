from sqlalchemy import select

from app.models import User


async def test_db_fixture_creates_user(db):
    user = User(email="alice@example.com", name="Alice")
    db.add(user)
    await db.flush()

    result = await db.execute(select(User).where(User.email == "alice@example.com"))
    found = result.scalar_one()
    assert found.id == user.id


async def test_db_fixture_rolls_back_between_tests(db):
    # Should be empty even though the previous test added a user
    result = await db.execute(select(User).where(User.email == "alice@example.com"))
    assert result.first() is None
