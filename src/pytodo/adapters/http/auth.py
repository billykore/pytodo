"""Session cookie handling and the ``current_user`` dependency (inbound adapter)."""

from typing import Annotated

from fastapi import Depends, Request, Response, Security
from fastapi.security import APIKeyCookie

from pytodo.application.auth_service import AuthService
from pytodo.domain.session import SESSION_IDLE_LIMIT
from pytodo.domain.user import User

SESSION_COOKIE = "pytodo_session"
SESSION_MAX_AGE = int(SESSION_IDLE_LIMIT.total_seconds())

session_cookie = APIKeyCookie(
    name=SESSION_COOKIE,
    scheme_name="sessionCookie",
    auto_error=False,
    description=(
        "Opaque session token set by /auth/signup and /auth/login. HttpOnly, SameSite=Lax, "
        "Path=/, Max-Age=604800 (7 days, renewed on every authenticated request); Secure "
        "when served over HTTPS."
    ),
)

SessionToken = Annotated[str | None, Security(session_cookie)]
"""The session cookie's value, or ``None`` when the client sent none."""


def set_session_cookie(response: Response, request: Request, token: str) -> None:
    """Send the session cookie with a fresh 7-day lifetime.

    Args:
        response: Response to attach the cookie to.
        request: The current request; ``Secure`` is added when it arrived over HTTPS.
        token: The session token.
    """
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_MAX_AGE,
        path="/",
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )


def clear_session_cookie(response: Response, request: Request) -> None:
    """Tell the browser to drop the session cookie.

    Args:
        response: Response to attach the expired cookie to.
        request: The current request (for the ``Secure`` flag).
    """
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )


def current_user(request: Request, response: Response, token: SessionToken) -> User:
    """Return the logged-in user and renew the session cookie (FastAPI dependency).

    The ``AuthService`` is read from ``request.app.state.auth``, set by the composition
    root. FastAPI runs this once per request even when both a router and a handler
    declare it.

    Args:
        request: The current request.
        response: The response the cookie is renewed on.
        token: The session cookie's value.

    Returns:
        The logged-in user.

    Raises:
        NotAuthenticatedError: If there is no valid session (mapped to 401).
    """
    auth: AuthService = request.app.state.auth
    user = auth.authenticate(token)
    if token:  # always true here: authenticate() rejects a missing token
        set_session_cookie(response, request, token)
    return user


CurrentUser = Annotated[User, Depends(current_user)]
"""Handler parameter type that resolves to the logged-in user."""
