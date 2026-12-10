"""URL table for the /auth endpoints and their OpenAPI metadata (inbound adapter)."""

from fastapi import APIRouter, Response

from pytodo.adapters.http.auth import CurrentUser
from pytodo.adapters.http.auth_handlers import AuthHandler
from pytodo.adapters.http.schemas import ErrorResponse, UserResponse, ValidationErrorResponse

INVALID = {
    "model": ValidationErrorResponse,
    "description": "The request is invalid; each item names the field and the problem.",
}

NOT_AUTHENTICATED = {
    "model": ErrorResponse,
    "description": "No valid session (missing, unknown, expired or logged out).",
    "content": {"application/json": {"example": {"detail": "Not authenticated"}}},
}

BAD_CREDENTIALS = {
    "model": ErrorResponse,
    "description": "Email or password is incorrect (same answer for both).",
    "content": {"application/json": {"example": {"detail": "Email or password is incorrect"}}},
}

EMAIL_TAKEN = {
    "model": ErrorResponse,
    "description": "An account with this email already exists.",
    "content": {
        "application/json": {"example": {"detail": "An account with this email already exists"}}
    },
}


def create_auth_router(handler: AuthHandler) -> APIRouter:
    """Build the ``/auth`` router.

    Args:
        handler: Object whose methods serve the endpoints.

    Returns:
        A router with the account operations registered.
    """
    router = APIRouter(prefix="/auth", tags=["auth"])

    def get_current_user(user: CurrentUser) -> UserResponse:
        """Return the logged-in user (and renew the session).

        Args:
            user: The user resolved from the session cookie.

        Returns:
            The user.
        """
        return handler.me(user)

    router.add_api_route(
        "/signup",
        handler.sign_up,
        methods=["POST"],
        operation_id="sign_up",
        summary="Create an account",
        description=(
            "Create an account and log it in. Anyone may sign up. The email is trimmed, "
            "lowercased and must not already be registered. The first account whose sign-up "
            "completes also receives every todo that existed before accounts were introduced."
        ),
        response_model=UserResponse,
        status_code=201,
        responses={409: EMAIL_TAKEN, 422: INVALID},
    )
    router.add_api_route(
        "/login",
        handler.log_in,
        methods=["POST"],
        operation_id="log_in",
        summary="Log in",
        description=(
            "Log in with email and password and start a new session on this device. Other "
            "sessions of the same user are unaffected. The same 401 is returned for an "
            "unknown email and for a wrong password."
        ),
        response_model=UserResponse,
        responses={401: BAD_CREDENTIALS, 422: INVALID},
    )
    router.add_api_route(
        "/logout",
        handler.log_out,
        methods=["POST"],
        operation_id="log_out",
        summary="Log out",
        description=(
            "End this device's session and clear the cookie. Sessions on other devices stay "
            "active. Succeeds even when there is no valid session."
        ),
        status_code=204,
        response_class=Response,
        responses={204: {"description": "Logged out; the cookie is cleared (`Max-Age=0`)."}},
    )
    router.add_api_route(
        "/me",
        get_current_user,
        methods=["GET"],
        operation_id="get_current_user",
        summary="Get the current user",
        description="Return the logged-in user and extend the session by 7 days.",
        response_model=UserResponse,
        responses={401: NOT_AUTHENTICATED},
    )
    return router
