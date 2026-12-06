"""Todo use cases. Depends only on the domain and the ``TodoRepository`` port."""

from pytodo.application.ports import TodoRepository
from pytodo.domain.errors import TodoNotFoundError
from pytodo.domain.todo import UNSET, Todo, _Unset


class TodoService:
    """Create, list, view, update and delete todos."""

    def __init__(self, repository: TodoRepository) -> None:
        """Create the service.

        Args:
            repository: Where todos are stored.
        """
        self._repository = repository

    def create(self, title: str, description: str | None = None) -> Todo:
        """Create and store a todo.

        Args:
            title: Raw title; it is trimmed.
            description: Optional description.

        Returns:
            The stored todo, with its assigned ``id``.

        Raises:
            TodoValidationError: If the title or description is invalid.
        """
        return self._repository.add(Todo.create(title, description))

    def list(self) -> list[Todo]:
        """List all todos.

        Returns:
            Every todo, newest first; empty if there are none.
        """
        return self._repository.list()

    def get(self, todo_id: int) -> Todo:
        """Return one todo.

        Args:
            todo_id: Identifier of the todo.

        Returns:
            The todo.

        Raises:
            TodoNotFoundError: If it does not exist.
        """
        todo = self._repository.get(todo_id)
        if todo is None:
            raise TodoNotFoundError(todo_id)
        return todo

    def update(
        self,
        todo_id: int,
        *,
        title: str | _Unset = UNSET,
        description: str | None | _Unset = UNSET,
        completed: bool | _Unset = UNSET,
    ) -> Todo:
        """Partially update a todo; omitted fields are unchanged.

        Args:
            todo_id: Identifier of the todo.
            title: New title, or ``UNSET`` to keep it.
            description: New description, ``None`` to clear it, or ``UNSET`` to keep it.
            completed: New completion status, or ``UNSET`` to keep it.

        Returns:
            The todo as now stored.

        Raises:
            TodoNotFoundError: If it does not exist.
            TodoValidationError: If a provided field is invalid (nothing is stored).
        """
        todo = self.get(todo_id)
        todo.update(title=title, description=description, completed=completed)
        return self._repository.update(todo)

    def delete(self, todo_id: int) -> None:
        """Permanently delete a todo.

        Args:
            todo_id: Identifier of the todo.

        Raises:
            TodoNotFoundError: If it does not exist.
        """
        if not self._repository.delete(todo_id):
            raise TodoNotFoundError(todo_id)
