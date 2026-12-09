"""Session expiry rule."""

from datetime import timedelta

from pytodo.domain.session import SESSION_IDLE_LIMIT, Session
from pytodo.domain.todo import now


def make(last_used):
    return Session(id=1, user_id=1, token_hash="h", created_at=last_used, last_used_at=last_used)


def test_idle_limit_is_seven_days():
    assert timedelta(days=7) == SESSION_IDLE_LIMIT


def test_expiry_boundary():
    t = now()
    session = make(t)
    assert not session.is_expired(t + timedelta(days=7) - timedelta(seconds=1))
    assert session.is_expired(t + timedelta(days=7))
    assert session.is_expired(t + timedelta(days=30))
