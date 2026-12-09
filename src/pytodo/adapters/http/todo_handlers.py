"""Request handlers for todos: translate HTTP input and output to use-case calls."""

from typing import Annotated

from fastapi import Body, Path

from pytodo.adapters.http.auth import CurrentUser
from pytodo.adapters.http.schemas import TodoCreate, TodoResponse, TodoUpdate
from pytodo.application.todo_service import TodoService

TodoId = Annotated[int, Path(ge=1, description="Identifier of the todo.")]


class TodoHandler:
    """Handles the todo endpoints."""

    def __init__(self, service: TodoService) -> None:
        """Create the handler.

        Args:
            service: Todo use cases.
        """
        self._service = service

    def list_todos(self, user: CurrentUser) -> list[TodoResponse]:
        """List the current user's todos.

        Args:
            user: The logged-in user.

        Returns:
            Their todos, newest first.
        """
        return [TodoResponse.from_domain(t) for t in self._service.list(user.id)]

    def create_todo(
        self,
        user: CurrentUser,
        body: Annotated[
            TodoCreate,
            Body(
                openapi_examples={
                    "minimal": {"value": {"title": "Buy milk"}},
                    "full": {
                        "value": {"title": "Buy milk", "description": "2 litres, semi-skimmed"}
                    },
                }
            ),
        ],
    ) -> TodoResponse:
        """Create a todo owned by the current user.

        Args:
            user: The logged-in user.
            body: Title and optional description.

        Returns:
            The created todo (201).

        Raises:
            TodoValidationError: If the domain rejects the values (mapped to 422).
        """
        return TodoResponse.from_domain(self._service.create(user.id, body.title, body.description))

    def get_todo(self, user: CurrentUser, todo_id: TodoId) -> TodoResponse:
        """Return one of the current user's todos.

        Args:
            user: The logged-in user.
            todo_id: Identifier of the todo.

        Returns:
            The todo.

        Raises:
            TodoNotFoundError: If it does not exist or is another user's (mapped to 404).
        """
        return TodoResponse.from_domain(self._service.get(user.id, todo_id))

    def update_todo(
        self,
        user: CurrentUser,
        todo_id: TodoId,
        body: Annotated[
            TodoUpdate,
            Body(
                openapi_examples={
                    "complete": {"value": {"completed": True}},
                    "rename": {"value": {"title": "Buy oat milk"}},
                    "clear_description": {"value": {"description": None}},
                }
            ),
        ],
    ) -> TodoResponse:
        """Apply only the fields present in the request body.

        Args:
            user: The logged-in user.
            todo_id: Identifier of the todo.
            body: Fields to change; omitted fields are untouched.

        Returns:
            The updated todo.

        Raises:
            TodoNotFoundError: If it does not exist or is another user's (mapped to 404).
            TodoValidationError: If the domain rejects the values (mapped to 422).
        """
        changes = {name: getattr(body, name) for name in body.model_fields_set}
        return TodoResponse.from_domain(self._service.update(user.id, todo_id, **changes))

    def delete_todo(self, user: CurrentUser, todo_id: TodoId) -> None:
        """Delete a todo; the route answers 204 with no body.

        Returns ``None`` rather than a ``Response`` so the session cookie renewed by the
        ``current_user`` dependency is kept on the response (research §4).

        Args:
            user: The logged-in user.
            todo_id: Identifier of the todo.

        Raises:
            TodoNotFoundError: If it does not exist or is another user's (mapped to 404).
        """
        self._service.delete(user.id, todo_id)
