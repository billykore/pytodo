"""Unit tests for TodoService using an in-memory repository."""

import pytest
from fakes import InMemoryTodoRepository

from pytodo.application.todo_service import TodoService
from pytodo.domain.errors import TodoNotFoundError, TodoValidationError


@pytest.fixture
def service() -> TodoService:
    return TodoService(InMemoryTodoRepository())


def test_create_assigns_id_and_stores(service):
    todo = service.create("Buy milk", "2 litres")
    assert todo.id == 1
    assert service.get(1).title == "Buy milk"


def test_create_invalid_stores_nothing(service):
    with pytest.raises(TodoValidationError):
        service.create("   ")
    assert service.list() == []


def test_list_empty(service):
    assert service.list() == []


def test_list_newest_first(service):
    for title in ("a", "b", "c"):
        service.create(title)
    assert [t.title for t in service.list()] == ["c", "b", "a"]


def test_get_unknown_raises(service):
    with pytest.raises(TodoNotFoundError) as exc:
        service.get(99)
    assert str(exc.value) == "Todo 99 not found"


def test_update_success(service):
    todo = service.create("a")
    updated = service.update(todo.id, title="b", completed=True)
    assert (updated.title, updated.completed) == ("b", True)
    assert service.get(todo.id).title == "b"


def test_update_unknown_raises(service):
    with pytest.raises(TodoNotFoundError):
        service.update(5, completed=True)


def test_update_invalid_leaves_stored_unchanged(service):
    todo = service.create("a")
    with pytest.raises(TodoValidationError):
        service.update(todo.id, title="")
    assert service.get(todo.id).title == "a"


def test_delete_removes(service):
    a, b = service.create("a"), service.create("b")
    service.delete(a.id)
    assert [t.id for t in service.list()] == [b.id]


def test_delete_unknown_or_twice_raises(service):
    todo = service.create("a")
    service.delete(todo.id)
    with pytest.raises(TodoNotFoundError):
        service.delete(todo.id)
