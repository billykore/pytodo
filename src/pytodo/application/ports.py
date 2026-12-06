"""Ports (interfaces) the application layer depends on."""

from typing import Protocol

from pytodo.domain.todo import Todo


class TodoRepository(Protocol):
    """Persistence contract for todos.

    Implementations only store and retrieve; validation and "not found" decisions
    belong to the application service.
    """

    def add(self, todo: Todo) -> Todo:
        """Store a new todo (``id`` is ``None``) and return it with its assigned ``id``."""
        ...

    def get(self, todo_id: int) -> Todo | None:
        """Return the todo with this id, or ``None`` if it does not exist."""
        ...

    def list(self) -> list[Todo]:
        """Return all todos, newest first (``created_at`` then ``id`` descending)."""
        ...

    def update(self, todo: Todo) -> Todo:
        """Persist the changed fields of an already-stored todo and return it."""
        ...

    def delete(self, todo_id: int) -> bool:
        """Remove the todo; return ``True`` if it existed, ``False`` otherwise."""
        ...
