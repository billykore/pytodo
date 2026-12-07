"""Composition root: the only module that knows every layer and wires them together."""

import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from pytodo.adapters.http.handlers import TodoHandler
from pytodo.adapters.http.routes import create_router
from pytodo.adapters.persistence.sqlalchemy_repository import (
    Base,
    SqlAlchemyTodoRepository,
)
from pytodo.application.todo_service import TodoService
from pytodo.domain.errors import TodoNotFoundError, TodoValidationError

DEFAULT_DATABASE_URL = "sqlite:///./pytodo.db"


def create_app(database_url: str | None = None) -> FastAPI:
    """Build the FastAPI application.

    Args:
        database_url: SQLAlchemy URL; defaults to ``PYTODO_DATABASE_URL`` or
            ``sqlite:///./pytodo.db``.

    Returns:
        A fully wired application (tables are created if missing).
    """
    url = database_url or os.environ.get("PYTODO_DATABASE_URL", DEFAULT_DATABASE_URL)
    engine = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(engine, expire_on_commit=False)

    app = FastAPI(
        title="PyTodo API",
        version="0.1.0",
        description=(
            "Personal todo list REST API. No authentication in this phase; all todos "
            "belong to a single user. Times are in Asia/Jakarta (UTC+07:00)."
        ),
        openapi_tags=[{"name": "todos", "description": "Create, read, update and delete todos."}],
    )
    repository = SqlAlchemyTodoRepository(session_factory)
    handler = TodoHandler(TodoService(repository))
    app.include_router(create_router(handler))

    @app.exception_handler(TodoNotFoundError)
    def not_found(_: Request, exc: TodoNotFoundError) -> JSONResponse:
        """Map a missing todo to 404.

        Args:
            _: The request (unused).
            exc: The raised error.

        Returns:
            A 404 response with ``{"detail": "Todo <id> not found"}``.
        """
        return JSONResponse({"detail": str(exc)}, status_code=404)

    @app.exception_handler(TodoValidationError)
    def invalid(_: Request, exc: TodoValidationError) -> JSONResponse:
        """Map a domain rule violation to 422 in FastAPI's validation-error shape.

        Args:
            _: The request (unused).
            exc: The raised error.

        Returns:
            A 422 response listing the offending field.
        """
        item = {"loc": ["body", exc.field], "msg": exc.message, "type": "value_error"}
        return JSONResponse({"detail": [item]}, status_code=422)

    return app
