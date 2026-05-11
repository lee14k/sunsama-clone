from uuid import uuid4

from app.auth import sign_session_cookie, unsign_session_cookie


def test_session_cookie_round_trip():
    session_id = uuid4()
    cookie = sign_session_cookie(session_id)
    assert unsign_session_cookie(cookie) == session_id


def test_invalid_cookie_returns_none():
    assert unsign_session_cookie("not-a-real-cookie") is None
    assert unsign_session_cookie("") is None
