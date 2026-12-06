"""Composition root: the only module that knows every layer and wires them together."""

import os
from collections.abc import Iterator

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from pytodo.adapters.http import routes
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

    def get_session() -> Iterator[Session]:
        """Provide one session per request and close it afterwards.

        Yields:
            An open SQLAlchemy session.
        """
        with session_factory() as session:
            yield session

    def build_service(session: Session = Depends(get_session)) -> TodoService:
        """Wire the service to the SQLAlchemy repository.

        Args:
            session: Per-request session.

        Returns:
            A service backed by the SQLite repository.
        """
        return TodoService(SqlAlchemyTodoRepository(session))

    app = FastAPI(
        title="PyTodo API",
        version="0.1.0",
        description=(
            "Personal todo list REST API. No authentication in this phase; all todos "
            "belong to a single user. Times are in Asia/Jakarta (UTC+07:00)."
        ),
        openapi_tags=[{"name": "todos", "description": "Create, read, update and delete todos."}],
    )
    app.include_router(routes.router)
    app.dependency_overrides[routes.get_service] = build_service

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
