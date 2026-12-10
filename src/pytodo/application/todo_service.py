"""Todo use cases. Depends only on the domain and the ``TodoRepository`` port."""

from pytodo.application.ports import TodoRepository
from pytodo.domain.errors import TodoNotFoundError
from pytodo.domain.todo import UNSET, Todo, _Unset


class TodoService:
    """Create, list, view, update and delete a user's own todos.

    Every operation takes the caller's ``owner_id``; another user's todo behaves exactly
    like one that does not exist (``TodoNotFoundError``).
    """

    def __init__(self, repository: TodoRepository) -> None:
        """Create the service.

        Args:
            repository: Where todos are stored.
        """
        self._repository = repository

    def create(self, owner_id: int, title: str, description: str | None = None) -> Todo:
        """Create and store a todo owned by ``owner_id``.

        Args:
            owner_id: The user creating the todo.
            title: Raw title; it is trimmed.
            description: Optional description.

        Returns:
            The stored todo, with its assigned ``id``.

        Raises:
            TodoValidationError: If the title or description is invalid.
        """
        return self._repository.add(Todo.create(owner_id, title, description))

    def list(self, owner_id: int) -> list[Todo]:
        """List a user's todos.

        Args:
            owner_id: The user whose todos to list.

        Returns:
            Their todos, newest first; empty if there are none.
        """
        return self._repository.list(owner_id)

    def get(self, owner_id: int, todo_id: int) -> Todo:
        """Return one of a user's todos.

        Args:
            owner_id: The user asking.
            todo_id: Identifier of the todo.

        Returns:
            The todo.

        Raises:
            TodoNotFoundError: If it does not exist or belongs to another user.
        """
        todo = self._repository.get(owner_id, todo_id)
        if todo is None:
            raise TodoNotFoundError(todo_id)
        return todo

    def update(
        self,
        owner_id: int,
        todo_id: int,
        *,
        title: str | _Unset = UNSET,
        description: str | None | _Unset = UNSET,
        completed: bool | _Unset = UNSET,
    ) -> Todo:
        """Partially update a todo; omitted fields are unchanged.

        Args:
            owner_id: The user asking.
            todo_id: Identifier of the todo.
            title: New title, or ``UNSET`` to keep it.
            description: New description, ``None`` to clear it, or ``UNSET`` to keep it.
            completed: New completion status, or ``UNSET`` to keep it.

        Returns:
            The todo as now stored.

        Raises:
            TodoNotFoundError: If it does not exist or belongs to another user.
            TodoValidationError: If a provided field is invalid (nothing is stored).
        """
        todo = self.get(owner_id, todo_id)
        todo.update(title=title, description=description, completed=completed)
        return self._repository.update(todo)

    def delete(self, owner_id: int, todo_id: int) -> None:
        """Permanently delete one of a user's todos.

        Args:
            owner_id: The user asking.
            todo_id: Identifier of the todo.

        Raises:
            TodoNotFoundError: If it does not exist or belongs to another user.
        """
        if not self._repository.delete(owner_id, todo_id):
            raise TodoNotFoundError(todo_id)
