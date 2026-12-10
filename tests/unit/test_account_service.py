"""AccountService.sign_up with in-memory fakes."""

import pytest
from fakes import FakePasswordHasher, InMemoryTodoRepository, InMemoryUserRepository

from pytodo.application.account_service import AccountService
from pytodo.domain.errors import EmailTakenError, UserValidationError
from pytodo.domain.todo import Todo


@pytest.fixture
def users():
    return InMemoryUserRepository()


@pytest.fixture
def hasher():
    return FakePasswordHasher()


@pytest.fixture
def todos():
    return InMemoryTodoRepository()


@pytest.fixture
def accounts(users, hasher, todos):
    return AccountService(users, hasher, todos)


def test_sign_up_stores_normalized_user_with_hash(accounts, users):
    user = accounts.sign_up(" Ana ", "Ana@Example.com", "correct horse")
    assert user.id is not None
    stored = users.get(user.id)
    assert (stored.name, stored.email) == ("Ana", "ana@example.com")
    assert stored.password_hash == "fake$correct horse"


def test_short_password_is_refused_before_hashing(accounts, hasher):
    with pytest.raises(UserValidationError) as info:
        accounts.sign_up("Ana", "ana@example.com", "short")
    assert info.value.code == "password_too_short"
    assert hasher.hash_calls == []


@pytest.mark.parametrize(
    ("name", "email", "code"),
    [("  ", "ana@example.com", "name_required"), ("Ana", "ana@example", "email_invalid")],
)
def test_invalid_fields(accounts, name, email, code):
    with pytest.raises(UserValidationError) as info:
        accounts.sign_up(name, email, "correct horse")
    assert info.value.code == code


def test_duplicate_email_in_any_case(accounts):
    accounts.sign_up("Ana", "ana@example.com", "correct horse")
    with pytest.raises(EmailTakenError):
        accounts.sign_up("Ana 2", "ANA@example.com", "another pass")


# --- 004 US4: the first sign-up claims todos from before accounts (FR-017) -------------


def test_first_sign_up_claims_existing_todos(accounts, todos):
    from dataclasses import replace

    for title in ("old a", "old b"):
        todos.add(replace(Todo.create(1, title), owner_id=None))
    ana = accounts.sign_up("Ana", "ana@example.com", "correct horse")
    assert [t.title for t in todos.list(ana.id)] == ["old b", "old a"]
    bo = accounts.sign_up("Bo", "bo@example.com", "correct horse")
    assert todos.list(bo.id) == []
