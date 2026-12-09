"""Composition root: the only module that knows every layer and wires them together."""

import os
from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from pytodo.adapters.http.auth import clear_session_cookie
from pytodo.adapters.http.auth_handlers import AuthHandler
from pytodo.adapters.http.auth_routes import create_auth_router
from pytodo.adapters.http.todo_handlers import TodoHandler
from pytodo.adapters.http.todo_routes import create_router
from pytodo.adapters.persistence.schema import upgrade_schema
from pytodo.adapters.persistence.session_repository import SqlAlchemySessionRepository
from pytodo.adapters.persistence.todo_repository import (
    Base,
    SqlAlchemyTodoRepository,
)
from pytodo.adapters.persistence.user_repository import SqlAlchemyUserRepository
from pytodo.adapters.security.scrypt_hasher import ScryptPasswordHasher
from pytodo.application.account_service import AccountService
from pytodo.application.auth_service import AuthService
from pytodo.application.ports import PasswordHasher
from pytodo.application.todo_service import TodoService
from pytodo.domain.errors import (
    EmailTakenError,
    InvalidCredentialsError,
    NotAuthenticatedError,
    TodoNotFoundError,
    TodoValidationError,
    UserValidationError,
)

DEFAULT_DATABASE_URL = "sqlite:///./pytodo.db"
# Where `npm run build` in frontend/ writes the web app.
DEFAULT_WEB_DIR = Path(__file__).parent / "adapters" / "web" / "static"
# Responses under these paths carry user data and must never be cached (research §10).
NO_STORE_PREFIXES = ("/auth", "/todos")


def create_app(
    database_url: str | None = None,
    web_dir: Path | None = None,
    password_hasher: PasswordHasher | None = None,
) -> FastAPI:
    """Build the FastAPI application.

    Args:
        database_url: SQLAlchemy URL; defaults to ``PYTODO_DATABASE_URL`` or
            ``sqlite:///./pytodo.db``.
        web_dir: Folder holding the built web app; defaults to ``adapters/web/static``
            inside this package. Served at ``/`` only if it exists, so the API also runs
            without the web app being built.
        password_hasher: Password protection; defaults to ``ScryptPasswordHasher()`` at
            production cost. Tests pass a cheaper one.

    Returns:
        A fully wired application (tables are created if missing).
    """
    url = database_url or os.environ.get("PYTODO_DATABASE_URL", DEFAULT_DATABASE_URL)
    engine = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    upgrade_schema(engine)
    session_factory = sessionmaker(engine, expire_on_commit=False)

    app = FastAPI(
        title="PyTodo API",
        version="0.2.0",
        description=(
            "Todo list REST API with accounts. Sign up or log in under /auth; the server "
            "then sets an HttpOnly `pytodo_session` cookie that authenticates every /todos "
            "request. Each user sees only their own todos. Times are in Asia/Jakarta "
            "(UTC+07:00). Every /auth and /todos response carries `Cache-Control: no-store`."
        ),
        openapi_tags=[
            {
                "name": "auth",
                "description": "Create an account, log in and out, and read the current user.",
            },
            {"name": "todos", "description": "Create, read, update and delete your own todos."},
        ],
    )
    hasher = password_hasher or ScryptPasswordHasher()
    users = SqlAlchemyUserRepository(session_factory)
    sessions = SqlAlchemySessionRepository(session_factory)
    todos = SqlAlchemyTodoRepository(session_factory)
    auth = AuthService(users, sessions, hasher)
    app.state.auth = auth  # read by the current_user dependency
    accounts = AccountService(users, hasher, todos)
    app.include_router(create_auth_router(AuthHandler(auth, accounts)))
    app.include_router(create_router(TodoHandler(TodoService(todos))))

    _add_error_handlers(app)

    @app.middleware("http")
    async def no_store(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Forbid caching of every /auth and /todos response.

        Args:
            request: The incoming request.
            call_next: The rest of the app.

        Returns:
            The app's response, with ``Cache-Control: no-store`` on user-data paths.
        """
        response = await call_next(request)
        if request.url.path.startswith(NO_STORE_PREFIXES):
            response.headers["Cache-Control"] = "no-store"
        return response

    # Mounted last so the API, /docs and /openapi.json keep priority over static files.
    web_dir = web_dir or DEFAULT_WEB_DIR
    if web_dir.is_dir():
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")

    return app


def _add_error_handlers(app: FastAPI) -> None:
    """Map domain errors to HTTP responses.

    Args:
        app: The application to register the handlers on.
    """

    @app.exception_handler(RequestValidationError)
    def request_invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        """Return 422 without echoing submitted values (no ``input``), so passwords never leak.

        Args:
            _: The request (unused).
            exc: The raised error.

        Returns:
            A 422 response whose items carry only ``loc``, ``msg`` and ``type``.
        """
        items = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return JSONResponse({"detail": items}, status_code=422)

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

    @app.exception_handler(UserValidationError)
    def user_invalid(_: Request, exc: UserValidationError) -> JSONResponse:
        """Map an account rule violation to 422, with the rule's code as ``type``.

        Args:
            _: The request (unused).
            exc: The raised error.

        Returns:
            A 422 response listing the offending field.
        """
        item = {"loc": ["body", exc.field], "msg": exc.message, "type": exc.code}
        return JSONResponse({"detail": [item]}, status_code=422)

    @app.exception_handler(EmailTakenError)
    def email_taken(_: Request, exc: EmailTakenError) -> JSONResponse:
        """Map a duplicate email to 409.

        Args:
            _: The request (unused).
            exc: The raised error.

        Returns:
            A 409 response with the error message.
        """
        return JSONResponse({"detail": str(exc)}, status_code=409)

    @app.exception_handler(InvalidCredentialsError)
    def bad_credentials(_: Request, exc: InvalidCredentialsError) -> JSONResponse:
        """Map a failed login to 401 (same answer for unknown email and wrong password).

        Args:
            _: The request (unused).
            exc: The raised error.

        Returns:
            A 401 response with the error message.
        """
        return JSONResponse({"detail": str(exc)}, status_code=401)

    @app.exception_handler(NotAuthenticatedError)
    def not_authenticated(request: Request, _: NotAuthenticatedError) -> JSONResponse:
        """Map a missing or invalid session to 401 and drop the stale cookie.

        Args:
            request: The request (for the cookie's ``Secure`` flag).
            _: The raised error (unused).

        Returns:
            A 401 response that also clears the session cookie.
        """
        response = JSONResponse({"detail": "Not authenticated"}, status_code=401)
        clear_session_cookie(response, request)
        return response
