"""Ports (interfaces) the application layer depends on."""

from datetime import datetime
from typing import Protocol

from pytodo.domain.session import Session
from pytodo.domain.todo import Todo
from pytodo.domain.user import User


class TodoRepository(Protocol):
    """Persistence contract for todos.

    Implementations only store and retrieve; validation and "not found" decisions
    belong to the application service. Reads and deletes match only the given owner's
    rows, so another user's todo is indistinguishable from a missing one.
    """

    def add(self, todo: Todo) -> Todo:
        """Store a new todo.

        Args:
            todo: Todo whose ``id`` is ``None``.

        Returns:
            The stored todo with its assigned ``id``.
        """
        ...

    def get(self, owner_id: int, todo_id: int) -> Todo | None:
        """Look up one of an owner's todos.

        Args:
            owner_id: The user whose todo it must be.
            todo_id: Identifier to look up.

        Returns:
            The todo, or ``None`` if it does not exist or belongs to someone else.
        """
        ...

    def list(self, owner_id: int) -> list[Todo]:
        """List an owner's todos.

        Args:
            owner_id: The user whose todos to list.

        Returns:
            Their todos, newest first (``created_at`` then ``id`` descending); empty if none.
        """
        ...

    def update(self, todo: Todo) -> Todo:
        """Persist the changed fields of an already-stored todo.

        The caller has already checked ownership (via ``get``); the owner never changes.

        Args:
            todo: Stored todo (``id`` set) carrying the new values.

        Returns:
            The todo as now stored.
        """
        ...

    def delete(self, owner_id: int, todo_id: int) -> bool:
        """Remove one of an owner's todos.

        Args:
            owner_id: The user whose todo it must be.
            todo_id: Identifier to remove.

        Returns:
            ``True`` if it existed, belonged to the owner and was removed; ``False`` otherwise.
        """
        ...

    def claim_unowned(self, owner_id: int) -> int:
        """Give every todo without an owner to a user, atomically (FR-017).

        Args:
            owner_id: The user receiving the todos.

        Returns:
            How many todos were claimed; ``0`` once they have all been claimed.
        """
        ...


class UserRepository(Protocol):
    """Persistence contract for user accounts.

    Emails are stored exactly as given; callers pass already-normalized emails.
    """

    def add(self, user: User) -> User:
        """Store a new user.

        Args:
            user: User whose ``id`` is ``None``.

        Returns:
            The stored user with its assigned ``id``.

        Raises:
            EmailTakenError: If an account with the same email already exists. This must
                hold even for concurrent calls (e.g. via a unique constraint).
        """
        ...

    def get(self, user_id: int) -> User | None:
        """Look up a user by identifier.

        Args:
            user_id: Identifier to look up.

        Returns:
            The user, or ``None`` if it does not exist.
        """
        ...

    def get_by_email(self, email: str) -> User | None:
        """Look up a user by email.

        Args:
            email: Normalized (trimmed, lowercased) email.

        Returns:
            The user, or ``None`` if no account has this email.
        """
        ...


class SessionRepository(Protocol):
    """Persistence contract for login sessions."""

    def add(self, session: Session) -> Session:
        """Store a new session.

        Args:
            session: Session whose ``id`` is ``None``.

        Returns:
            The stored session with its assigned ``id``.
        """
        ...

    def get_by_token_hash(self, token_hash: str) -> Session | None:
        """Look up a session by the hash of its token.

        Args:
            token_hash: Hex SHA-256 of the token.

        Returns:
            The session, or ``None`` if there is none.
        """
        ...

    def touch(self, session_id: int, at: datetime) -> None:
        """Record that a session was used.

        Args:
            session_id: Identifier of the session.
            at: New ``last_used_at``.
        """
        ...

    def delete(self, session_id: int) -> None:
        """Remove one session; does nothing if it does not exist.

        Args:
            session_id: Identifier of the session.
        """
        ...

    def delete_expired(self, before: datetime) -> int:
        """Remove every session last used at or before a time.

        Args:
            before: Sessions with ``last_used_at <= before`` are removed.

        Returns:
            How many sessions were removed.
        """
        ...


class PasswordHasher(Protocol):
    """One-way password protection (FR-009)."""

    def hash(self, password: str) -> str:
        """Protect a password.

        Args:
            password: The password as typed.

        Returns:
            A self-describing hash string; never contains the password.
        """
        ...

    def verify(self, password: str, password_hash: str) -> bool:
        """Check a password against a stored hash.

        Args:
            password: The password as typed.
            password_hash: A value previously returned by ``hash``.

        Returns:
            ``True`` if they match; ``False`` otherwise, including for malformed hashes.
        """
        ...
