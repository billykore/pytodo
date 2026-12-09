"""Login, session checks and logout. Depends only on the domain, ports and stdlib."""

import hashlib
import secrets
from collections.abc import Callable
from datetime import datetime

from pytodo.application.ports import PasswordHasher, SessionRepository, UserRepository
from pytodo.domain.errors import InvalidCredentialsError, NotAuthenticatedError
from pytodo.domain.session import SESSION_IDLE_LIMIT, Session
from pytodo.domain.todo import now
from pytodo.domain.user import User, normalize_email


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AuthService:
    """Starts, checks and ends login sessions.

    A session token is a random 256-bit value. Only its SHA-256 hash is stored, so a leaked
    database holds no usable sessions. A session expires after 7 days without use
    (``SESSION_IDLE_LIMIT``); each successful check resets that.
    """

    def __init__(
        self,
        users: UserRepository,
        sessions: SessionRepository,
        hasher: PasswordHasher,
        clock: Callable[[], datetime] = now,
    ) -> None:
        """Create the service.

        Args:
            users: Where accounts are stored.
            sessions: Where login sessions are stored.
            hasher: Password protection.
            clock: Source of the current time (injected for tests).
        """
        self._users = users
        self._sessions = sessions
        self._hasher = hasher
        self._clock = clock
        self._dummy_hash: str | None = None

    def log_in(self, email: str, password: str) -> tuple[User, str]:
        """Check an email and password and start a session on success.

        An unknown email still costs one password verification, so the response time does
        not reveal whether an email is registered (FR-008). Expired sessions are cleaned up.

        Args:
            email: Email as typed; trimmed and compared case-insensitively.
            password: Password as typed.

        Returns:
            The user and the new session token.

        Raises:
            InvalidCredentialsError: If the email is unknown or the password is wrong.
        """
        user = self._users.get_by_email(normalize_email(email))
        if user is None:
            self._hasher.verify(password, self._get_dummy_hash())
            raise InvalidCredentialsError()
        if not self._hasher.verify(password, user.password_hash):
            raise InvalidCredentialsError()
        self._sessions.delete_expired(self._clock() - SESSION_IDLE_LIMIT)
        return user, self.start_session(user)

    def start_session(self, user: User) -> str:
        """Log a user in on a new device.

        Args:
            user: A stored user (``id`` set).

        Returns:
            The session token to hand to the client. It is not stored anywhere.

        Raises:
            ValueError: If the user has not been stored yet.
        """
        if user.id is None:
            raise ValueError("cannot start a session for an unstored user")
        token = secrets.token_urlsafe(32)
        at = self._clock()
        self._sessions.add(
            Session(
                id=None,
                user_id=user.id,
                token_hash=_hash_token(token),
                created_at=at,
                last_used_at=at,
            )
        )
        return token

    def authenticate(self, token: str | None) -> User:
        """Return the user a session token belongs to, and record the use.

        Args:
            token: The client's session token, or ``None`` if it sent none.

        Returns:
            The logged-in user.

        Raises:
            NotAuthenticatedError: If the token is missing or unknown, the session has been
                idle for 7 days or more (it is then deleted), or its user no longer exists.
        """
        if not token:
            raise NotAuthenticatedError()
        session = self._sessions.get_by_token_hash(_hash_token(token))
        if session is None or session.id is None:
            raise NotAuthenticatedError()
        at = self._clock()
        if session.is_expired(at):
            self._sessions.delete(session.id)
            raise NotAuthenticatedError()
        user = self._users.get(session.user_id)
        if user is None:
            self._sessions.delete(session.id)
            raise NotAuthenticatedError()
        self._sessions.touch(session.id, at)
        return user

    def log_out(self, token: str | None) -> None:
        """End one session (this device). Other sessions of the same user are untouched.

        Args:
            token: The client's session token; a missing or unknown token does nothing.
        """
        if not token:
            return
        session = self._sessions.get_by_token_hash(_hash_token(token))
        if session is not None and session.id is not None:
            self._sessions.delete(session.id)

    def _get_dummy_hash(self) -> str | None:
        """Return a hash to verify against for unknown emails, computed on first use."""
        if self._dummy_hash is None:
            self._dummy_hash = self._hasher.hash(secrets.token_urlsafe(16))
        return self._dummy_hash
