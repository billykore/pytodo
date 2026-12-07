"""Domain errors raised by the todo business rules."""


class TodoError(Exception):
    """Base class for all todo domain errors."""


class TodoNotFoundError(TodoError):
    """Raised when a todo with the requested identifier does not exist."""

    def __init__(self, todo_id: int) -> None:
        """Create the error.

        Args:
            todo_id: Identifier that was looked up.
        """
        super().__init__(f"Todo {todo_id} not found")
        self.todo_id = todo_id


class TodoValidationError(TodoError):
    """Raised when a todo field violates a business rule."""

    def __init__(self, field: str, message: str) -> None:
        """Create the error.

        Args:
            field: Name of the offending field (e.g. ``"title"``).
            message: Human-readable explanation of the problem.
        """
        super().__init__(f"{field}: {message}")
        self.field = field
        self.message = message
