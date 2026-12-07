"""URL table for the todo endpoints and their OpenAPI metadata (inbound adapter)."""

from fastapi import APIRouter, Response

from pytodo.adapters.http.handlers import TodoHandler
from pytodo.adapters.http.schemas import ErrorResponse, TodoResponse, ValidationErrorResponse

_NOT_FOUND = {"model": ErrorResponse, "description": "No todo with this identifier exists."}
_INVALID = {
    "model": ValidationErrorResponse,
    "description": "The request is invalid; each item names the field and the problem.",
}


def create_router(handler: TodoHandler) -> APIRouter:
    """Build the ``/todos`` router.

    Args:
        handler: Object whose methods serve the endpoints.

    Returns:
        A router with the five todo operations registered.
    """
    router = APIRouter(prefix="/todos", tags=["todos"])
    router.add_api_route(
        "",
        handler.list_todos,
        methods=["GET"],
        operation_id="list_todos",
        summary="List todos",
        description="Return every todo, newest first.",
        response_model=list[TodoResponse],
    )
    router.add_api_route(
        "",
        handler.create_todo,
        methods=["POST"],
        operation_id="create_todo",
        summary="Create a todo",
        description="Create a new, not-completed todo.",
        response_model=TodoResponse,
        status_code=201,
        responses={422: _INVALID},
    )
    router.add_api_route(
        "/{todo_id}",
        handler.get_todo,
        methods=["GET"],
        operation_id="get_todo",
        summary="Get a todo",
        description="Return a single todo by its identifier.",
        response_model=TodoResponse,
        responses={404: _NOT_FOUND, 422: _INVALID},
    )
    router.add_api_route(
        "/{todo_id}",
        handler.update_todo,
        methods=["PATCH"],
        operation_id="update_todo",
        summary="Update a todo",
        description=(
            "Change any subset of title, description and completed. Fields left out are "
            "unchanged; `description: null` clears the description. An empty body changes nothing."
        ),
        response_model=TodoResponse,
        responses={404: _NOT_FOUND, 422: _INVALID},
    )
    router.add_api_route(
        "/{todo_id}",
        handler.delete_todo,
        methods=["DELETE"],
        operation_id="delete_todo",
        summary="Delete a todo",
        description="Permanently delete a todo.",
        status_code=204,
        response_class=Response,
        responses={404: _NOT_FOUND, 422: _INVALID},
    )
    return router
