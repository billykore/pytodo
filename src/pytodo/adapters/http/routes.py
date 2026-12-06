"""HTTP routes for todos (inbound adapter)."""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Response

from pytodo.adapters.http.schemas import (
    ErrorResponse,
    TodoCreate,
    TodoResponse,
    TodoUpdate,
    ValidationErrorResponse,
)
from pytodo.application.todo_service import TodoService

router = APIRouter(prefix="/todos", tags=["todos"])

_NOT_FOUND = {"model": ErrorResponse, "description": "No todo with this identifier exists."}
_INVALID = {
    "model": ValidationErrorResponse,
    "description": "The request is invalid; each item names the field and the problem.",
}
TodoId = Annotated[int, Path(ge=1, description="Identifier of the todo.")]


def get_service() -> TodoService:
    """Dependency placeholder; the composition root (``app.py``) overrides it.

    Raises:
        NotImplementedError: If the app was built without wiring this dependency.
    """
    raise NotImplementedError("get_service must be overridden by the composition root")


Service = Annotated[TodoService, Depends(get_service)]


@router.get(
    "",
    operation_id="list_todos",
    summary="List todos",
    description="Return every todo, newest first.",
    response_model=list[TodoResponse],
)
def list_todos(service: Service) -> list[TodoResponse]:
    """List all todos.

    Args:
        service: Todo use cases.

    Returns:
        Every todo, newest first.
    """
    return [TodoResponse.from_domain(t) for t in service.list()]


@router.post(
    "",
    operation_id="create_todo",
    summary="Create a todo",
    description="Create a new, not-completed todo.",
    response_model=TodoResponse,
    status_code=201,
    responses={422: _INVALID},
)
def create_todo(
    body: Annotated[
        TodoCreate,
        Body(
            openapi_examples={
                "minimal": {"value": {"title": "Buy milk"}},
                "full": {"value": {"title": "Buy milk", "description": "2 litres, semi-skimmed"}},
            }
        ),
    ],
    service: Service,
) -> TodoResponse:
    """Create a todo from the request body.

    Args:
        body: Title and optional description.
        service: Todo use cases.

    Returns:
        The created todo (201).

    Raises:
        TodoValidationError: If the domain rejects the values (mapped to 422).
    """
    return TodoResponse.from_domain(service.create(body.title, body.description))


@router.get(
    "/{todo_id}",
    operation_id="get_todo",
    summary="Get a todo",
    description="Return a single todo by its identifier.",
    response_model=TodoResponse,
    responses={404: _NOT_FOUND, 422: _INVALID},
)
def get_todo(todo_id: TodoId, service: Service) -> TodoResponse:
    """Return one todo.

    Args:
        todo_id: Identifier of the todo.
        service: Todo use cases.

    Returns:
        The todo.

    Raises:
        TodoNotFoundError: If it does not exist (mapped to 404).
    """
    return TodoResponse.from_domain(service.get(todo_id))


@router.patch(
    "/{todo_id}",
    operation_id="update_todo",
    summary="Update a todo",
    description=(
        "Change any subset of title, description and completed. Fields left out are "
        "unchanged; `description: null` clears the description. An empty body changes nothing."
    ),
    response_model=TodoResponse,
    responses={404: _NOT_FOUND, 422: _INVALID},
)
def update_todo(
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
    service: Service,
) -> TodoResponse:
    """Apply only the fields present in the request body.

    Args:
        todo_id: Identifier of the todo.
        body: Fields to change; omitted fields are untouched.
        service: Todo use cases.

    Returns:
        The updated todo.

    Raises:
        TodoNotFoundError: If it does not exist (mapped to 404).
        TodoValidationError: If the domain rejects the values (mapped to 422).
    """
    changes = {name: getattr(body, name) for name in body.model_fields_set}
    return TodoResponse.from_domain(service.update(todo_id, **changes))


@router.delete(
    "/{todo_id}",
    operation_id="delete_todo",
    summary="Delete a todo",
    description="Permanently delete a todo.",
    status_code=204,
    response_class=Response,
    responses={404: _NOT_FOUND, 422: _INVALID},
)
def delete_todo(todo_id: TodoId, service: Service) -> Response:
    """Delete a todo.

    Args:
        todo_id: Identifier of the todo.
        service: Todo use cases.

    Returns:
        An empty 204 response.

    Raises:
        TodoNotFoundError: If it does not exist (mapped to 404).
    """
    service.delete(todo_id)
    return Response(status_code=204)
