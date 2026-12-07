"""Request handlers for todos: translate HTTP input and output to use-case calls."""

from typing import Annotated

from fastapi import Body, Path, Response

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

    def list_todos(self) -> list[TodoResponse]:
        """List all todos.

        Returns:
            Every todo, newest first.
        """
        return [TodoResponse.from_domain(t) for t in self._service.list()]

    def create_todo(
        self,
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
        """Create a todo from the request body.

        Args:
            body: Title and optional description.

        Returns:
            The created todo (201).

        Raises:
            TodoValidationError: If the domain rejects the values (mapped to 422).
        """
        return TodoResponse.from_domain(self._service.create(body.title, body.description))

    def get_todo(self, todo_id: TodoId) -> TodoResponse:
        """Return one todo.

        Args:
            todo_id: Identifier of the todo.

        Returns:
            The todo.

        Raises:
            TodoNotFoundError: If it does not exist (mapped to 404).
        """
        return TodoResponse.from_domain(self._service.get(todo_id))

    def update_todo(
        self,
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
            todo_id: Identifier of the todo.
            body: Fields to change; omitted fields are untouched.

        Returns:
            The updated todo.

        Raises:
            TodoNotFoundError: If it does not exist (mapped to 404).
            TodoValidationError: If the domain rejects the values (mapped to 422).
        """
        changes = {name: getattr(body, name) for name in body.model_fields_set}
        return TodoResponse.from_domain(self._service.update(todo_id, **changes))

    def delete_todo(self, todo_id: TodoId) -> Response:
        """Delete a todo.

        Args:
            todo_id: Identifier of the todo.

        Returns:
            An empty 204 response.

        Raises:
            TodoNotFoundError: If it does not exist (mapped to 404).
        """
        self._service.delete(todo_id)
        return Response(status_code=204)
