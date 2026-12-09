"""Request handlers for /auth: translate HTTP input and output to account use cases."""

from typing import Annotated

from fastapi import Body, Request, Response

from pytodo.adapters.http.auth import SessionToken, clear_session_cookie, set_session_cookie
from pytodo.adapters.http.schemas import LoginRequest, SignUpRequest, UserResponse
from pytodo.application.account_service import AccountService
from pytodo.application.auth_service import AuthService
from pytodo.domain.user import User


class AuthHandler:
    """Handles the /auth endpoints."""

    def __init__(self, auth: AuthService, accounts: AccountService) -> None:
        """Create the handler.

        Args:
            auth: Login, session and logout use cases.
            accounts: Sign-up use case.
        """
        self._auth = auth
        self._accounts = accounts

    def sign_up(
        self,
        body: Annotated[
            SignUpRequest,
            Body(
                openapi_examples={
                    "sign_up": {
                        "value": {
                            "name": "Ana",
                            "email": "ana@example.com",
                            "password": "correct horse",
                        }
                    }
                }
            ),
        ],
        request: Request,
        response: Response,
    ) -> UserResponse:
        """Create an account and log it in.

        Args:
            body: Name, email and password.
            request: The current request (for the cookie's ``Secure`` flag).
            response: Response the session cookie is set on.

        Returns:
            The new user (201).

        Raises:
            UserValidationError: If a field breaks a rule (mapped to 422).
            EmailTakenError: If the email is already registered (mapped to 409).
        """
        user = self._accounts.sign_up(body.name, body.email, body.password)
        set_session_cookie(response, request, self._auth.start_session(user))
        return UserResponse.from_domain(user)

    def log_in(
        self,
        body: Annotated[
            LoginRequest,
            Body(
                openapi_examples={
                    "login": {"value": {"email": "ana@example.com", "password": "correct horse"}}
                }
            ),
        ],
        request: Request,
        response: Response,
    ) -> UserResponse:
        """Log in and set the session cookie.

        Args:
            body: Email and password.
            request: The current request (for the cookie's ``Secure`` flag).
            response: Response the cookie is set on.

        Returns:
            The logged-in user.

        Raises:
            InvalidCredentialsError: If the email or password is wrong (mapped to 401).
        """
        user, token = self._auth.log_in(body.email, body.password)
        set_session_cookie(response, request, token)
        return UserResponse.from_domain(user)

    def log_out(self, request: Request, token: SessionToken) -> Response:
        """End this device's session and clear the cookie; succeeds without a session.

        Args:
            request: The current request (for the cookie's ``Secure`` flag).
            token: The session cookie's value, if any.

        Returns:
            An empty 204 response that clears the session cookie.
        """
        self._auth.log_out(token)
        response = Response(status_code=204)
        clear_session_cookie(response, request)
        return response

    def me(self, user: User) -> UserResponse:
        """Return the logged-in user.

        Args:
            user: The user resolved from the session cookie.

        Returns:
            The user.
        """
        return UserResponse.from_domain(user)
