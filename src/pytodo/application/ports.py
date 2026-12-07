"""Ports (interfaces) the application layer depends on."""

from typing import Protocol

from pytodo.domain.todo import Todo


class TodoRepository(Protocol):
    """Persistence contract for todos.

    Implementations only store and retrieve; validation and "not found" decisions
    belong to the application service.
    """

    def add(self, todo: Todo) -> Todo:
        """Store a new todo.

        Args:
            todo: Todo whose ``id`` is ``None``.

        Returns:
            The stored todo with its assigned ``id``.
        """
        ...

    def get(self, todo_id: int) -> Todo | None:
        """Look up one todo.

        Args:
            todo_id: Identifier to look up.

        Returns:
            The todo, or ``None`` if it does not exist.
        """
        ...

    def list(self) -> list[Todo]:
        """List every todo.

        Returns:
            All todos, newest first (``created_at`` then ``id`` descending); empty if none.
        """
        ...

    def update(self, todo: Todo) -> Todo:
        """Persist the changed fields of an already-stored todo.

        Args:
            todo: Stored todo (``id`` set) carrying the new values.

        Returns:
            The todo as now stored.
        """
        ...

    def delete(self, todo_id: int) -> bool:
        """Remove a todo.

        Args:
            todo_id: Identifier to remove.

        Returns:
            ``True`` if it existed and was removed, ``False`` otherwise.
        """
        ...
