"""Unit tests for TodoService using an in-memory repository."""

import pytest
from fakes import InMemoryTodoRepository

from pytodo.application.todo_service import TodoService
from pytodo.domain.errors import TodoNotFoundError, TodoValidationError

OWNER = 1
OTHER = 2


@pytest.fixture
def service() -> TodoService:
    return TodoService(InMemoryTodoRepository())


def test_create_assigns_id_and_stores(service):
    todo = service.create(OWNER, "Buy milk", "2 litres")
    assert todo.id == 1
    assert service.get(OWNER, 1).title == "Buy milk"


def test_create_invalid_stores_nothing(service):
    with pytest.raises(TodoValidationError):
        service.create(OWNER, "   ")
    assert service.list(OWNER) == []


def test_list_empty(service):
    assert service.list(OWNER) == []


def test_list_newest_first(service):
    for title in ("a", "b", "c"):
        service.create(OWNER, title)
    assert [t.title for t in service.list(OWNER)] == ["c", "b", "a"]


def test_get_unknown_raises(service):
    with pytest.raises(TodoNotFoundError) as exc:
        service.get(OWNER, 99)
    assert str(exc.value) == "Todo 99 not found"


def test_update_success(service):
    todo = service.create(OWNER, "a")
    updated = service.update(OWNER, todo.id, title="b", completed=True)
    assert (updated.title, updated.completed) == ("b", True)
    assert service.get(OWNER, todo.id).title == "b"


def test_update_unknown_raises(service):
    with pytest.raises(TodoNotFoundError):
        service.update(OWNER, 5, completed=True)


def test_update_invalid_leaves_stored_unchanged(service):
    todo = service.create(OWNER, "a")
    with pytest.raises(TodoValidationError):
        service.update(OWNER, todo.id, title="")
    assert service.get(OWNER, todo.id).title == "a"


def test_delete_removes(service):
    a, b = service.create(OWNER, "a"), service.create(OWNER, "b")
    service.delete(OWNER, a.id)
    assert [t.id for t in service.list(OWNER)] == [b.id]


def test_delete_unknown_or_twice_raises(service):
    todo = service.create(OWNER, "a")
    service.delete(OWNER, todo.id)
    with pytest.raises(TodoNotFoundError):
        service.delete(OWNER, todo.id)


# --- 004 US4: owner scoping -------------------------------------------------------------


def test_other_owner_cannot_reach_a_todo(service):
    todo = service.create(OWNER, "Pay rent")
    assert service.list(OTHER) == []
    with pytest.raises(TodoNotFoundError):
        service.get(OTHER, todo.id)
    with pytest.raises(TodoNotFoundError):
        service.update(OTHER, todo.id, title="hijacked")
    with pytest.raises(TodoNotFoundError):
        service.delete(OTHER, todo.id)
    assert service.get(OWNER, todo.id).title == "Pay rent"


def test_each_owner_lists_only_their_own(service):
    service.create(OWNER, "mine")
    service.create(OTHER, "theirs")
    assert [t.title for t in service.list(OWNER)] == ["mine"]
    assert [t.title for t in service.list(OTHER)] == ["theirs"]
    assert service.create(OTHER, "x").owner_id == OTHER
