"""Domain errors raised by the todo and account business rules."""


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


class UserError(Exception):
    """Base class for all account and session errors."""


class UserValidationError(UserError):
    """Raised when a sign-up field (name, email, password) violates a rule."""

    def __init__(self, field: str, code: str, message: str) -> None:
        """Create the error.

        Args:
            field: Name of the offending field (``"name"``, ``"email"`` or ``"password"``).
            code: Machine-readable reason, e.g. ``"email_invalid"``.
            message: Human-readable explanation of the problem.
        """
        super().__init__(f"{field}: {message}")
        self.field = field
        self.code = code
        self.message = message


class EmailTakenError(UserError):
    """Raised when signing up with an email that already belongs to an account."""

    def __init__(self) -> None:
        """Create the error with its fixed, user-facing message."""
        super().__init__("An account with this email already exists")


class InvalidCredentialsError(UserError):
    """Raised when a login's email is unknown or its password is wrong (same for both)."""

    def __init__(self) -> None:
        """Create the error with its fixed, user-facing message."""
        super().__init__("Email or password is incorrect")


class NotAuthenticatedError(UserError):
    """Raised when a request has no valid session (missing, unknown or expired)."""

    def __init__(self) -> None:
        """Create the error with its fixed message."""
        super().__init__("Not authenticated")
