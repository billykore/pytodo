"""Unit tests for the Todo entity rules."""

import pytest

from pytodo.domain.errors import TodoValidationError
from pytodo.domain.todo import UNSET, Todo

OWNER = 1


def test_create_trims_title_and_defaults():
    todo = Todo.create(OWNER, "  Buy milk  ")
    assert todo.title == "Buy milk"
    assert todo.description is None
    assert todo.completed is False
    assert todo.id is None
    assert todo.created_at == todo.updated_at


def test_create_timestamps_are_jakarta():
    todo = Todo.create(OWNER, "x")
    assert todo.created_at.utcoffset().total_seconds() == 7 * 3600


@pytest.mark.parametrize("title", ["", "   ", "\t\n"])
def test_create_rejects_blank_title(title):
    with pytest.raises(TodoValidationError) as exc:
        Todo.create(OWNER, title)
    assert exc.value.field == "title"


def test_title_length_boundary():
    assert Todo.create(OWNER, "a" * 200).title == "a" * 200
    assert Todo.create(OWNER, "  " + "a" * 200 + "  ").title == "a" * 200
    with pytest.raises(TodoValidationError):
        Todo.create(OWNER, "a" * 201)


def test_description_length_boundary():
    assert Todo.create(OWNER, "x", "d" * 2000).description == "d" * 2000
    with pytest.raises(TodoValidationError) as exc:
        Todo.create(OWNER, "x", "d" * 2001)
    assert exc.value.field == "description"


def test_update_partial_fields_only():
    todo = Todo.create(OWNER, "a", "desc")
    todo.update(completed=True)
    assert (todo.title, todo.description, todo.completed) == ("a", "desc", True)
    todo.update(title="  b ")
    assert (todo.title, todo.completed) == ("b", True)


def test_update_none_clears_description():
    todo = Todo.create(OWNER, "a", "desc")
    todo.update(description=None)
    assert todo.description is None


def test_update_validates_and_changes_nothing_on_error():
    todo = Todo.create(OWNER, "a", "desc")
    with pytest.raises(TodoValidationError):
        todo.update(title="  ", completed=True)
    assert (todo.title, todo.completed) == ("a", False)


def test_update_refreshes_updated_at_only_on_change():
    todo = Todo.create(OWNER, "a")
    before = todo.updated_at
    todo.update(title="a", completed=False)  # same values
    todo.update()  # nothing provided
    assert todo.updated_at == before
    todo.update(completed=True)
    assert todo.updated_at > before
    assert todo.created_at == before


def test_unset_is_distinct_from_none():
    todo = Todo.create(OWNER, "a", "desc")
    todo.update(description=UNSET)
    assert todo.description == "desc"


def test_create_sets_owner():
    assert Todo.create(7, "x").owner_id == 7
