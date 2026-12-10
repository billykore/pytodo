"""AuthService: sessions, login and logout, with in-memory fakes and a fake clock."""

import hashlib
from datetime import timedelta

import pytest
from fakes import (
    FakeClock,
    FakePasswordHasher,
    InMemorySessionRepository,
    InMemoryUserRepository,
)

from pytodo.application.auth_service import AuthService
from pytodo.domain.errors import InvalidCredentialsError, NotAuthenticatedError
from pytodo.domain.user import User


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def users():
    return InMemoryUserRepository()


@pytest.fixture
def sessions():
    return InMemorySessionRepository()


@pytest.fixture
def hasher():
    return FakePasswordHasher()


@pytest.fixture
def auth(users, sessions, hasher, clock):
    return AuthService(users, sessions, hasher, clock=clock)


@pytest.fixture
def ana(users):
    return users.add(User.register("Ana", "ana@example.com", "fake$correct horse"))


# --- sessions ---------------------------------------------------------------------------


def test_start_session_stores_only_token_hash(auth, sessions, ana):
    token = auth.start_session(ana)
    assert len(token) >= 43
    [stored] = sessions.items.values()
    assert stored.token_hash == hashlib.sha256(token.encode()).hexdigest()
    assert token not in stored.token_hash
    assert stored.user_id == ana.id


def test_authenticate_returns_user_and_touches(auth, sessions, clock, ana):
    token = auth.start_session(ana)
    clock.advance(timedelta(hours=3))
    assert auth.authenticate(token).id == ana.id
    [stored] = sessions.items.values()
    assert stored.last_used_at == clock.now


def test_expiry_slides_with_use(auth, clock, ana):
    token = auth.start_session(ana)
    clock.advance(timedelta(days=6))
    auth.authenticate(token)
    clock.advance(timedelta(days=6))  # day 12, but only 6 days idle
    assert auth.authenticate(token).id == ana.id


def test_idle_for_seven_days_expires_and_is_deleted(auth, sessions, clock, ana):
    token = auth.start_session(ana)
    clock.advance(timedelta(days=7))
    with pytest.raises(NotAuthenticatedError):
        auth.authenticate(token)
    assert sessions.items == {}


@pytest.mark.parametrize("token", [None, "", "unknown-token"])
def test_missing_or_unknown_token(auth, token):
    with pytest.raises(NotAuthenticatedError):
        auth.authenticate(token)


def test_session_of_deleted_user(auth, users, ana):
    token = auth.start_session(ana)
    users.items.clear()
    with pytest.raises(NotAuthenticatedError):
        auth.authenticate(token)


# --- log in -----------------------------------------------------------------------------


def test_log_in_normalizes_email_and_returns_working_token(auth, ana):
    user, token = auth.log_in(" Ana@Example.com ", "correct horse")
    assert user.id == ana.id
    assert auth.authenticate(token).id == ana.id


def test_wrong_password(auth, ana):
    with pytest.raises(InvalidCredentialsError):
        auth.log_in("ana@example.com", "wrong horse")


def test_unknown_email_still_verifies_a_password(auth, hasher):
    with pytest.raises(InvalidCredentialsError):
        auth.log_in("nobody@example.com", "whatever pass")
    assert [p for p, _ in hasher.verify_calls] == ["whatever pass"]


def test_log_in_deletes_expired_sessions(auth, sessions, clock, ana):
    auth.start_session(ana)
    clock.advance(timedelta(days=7))
    auth.log_in("ana@example.com", "correct horse")
    assert len(sessions.items) == 1
    [remaining] = sessions.items.values()
    assert remaining.created_at == clock.now


def test_two_logins_give_independent_tokens(auth, ana):
    _, first = auth.log_in("ana@example.com", "correct horse")
    _, second = auth.log_in("ana@example.com", "correct horse")
    assert first != second
    assert auth.authenticate(first).id == auth.authenticate(second).id == ana.id


# --- log out ----------------------------------------------------------------------------


def test_log_out_ends_only_that_session(auth, ana):
    _, laptop = auth.log_in("ana@example.com", "correct horse")
    _, phone = auth.log_in("ana@example.com", "correct horse")
    auth.log_out(laptop)
    with pytest.raises(NotAuthenticatedError):
        auth.authenticate(laptop)
    assert auth.authenticate(phone).id == ana.id


@pytest.mark.parametrize("token", [None, "", "unknown-token"])
def test_log_out_without_a_session_does_nothing(auth, sessions, ana, token):
    auth.start_session(ana)
    auth.log_out(token)
    assert len(sessions.items) == 1
