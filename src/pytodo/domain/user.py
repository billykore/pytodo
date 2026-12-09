"""The ``User`` entity and the account rules (email, name, password). Framework-free."""

from dataclasses import dataclass
from datetime import datetime
from typing import Final

from pytodo.domain.errors import UserValidationError
from pytodo.domain.todo import now

NAME_MAX_LENGTH: Final = 100
EMAIL_MAX_LENGTH: Final = 254
PASSWORD_MIN_LENGTH: Final = 8
PASSWORD_MAX_LENGTH: Final = 128


def normalize_email(raw: str) -> str:
    """Return the canonical form of an email: trimmed and lowercased.

    Args:
        raw: Email as typed.

    Returns:
        The normalized email (not validated).
    """
    return raw.strip().lower()


def validate_email(raw: str) -> str:
    """Normalize an email and check that it is a valid address.

    Valid means: no whitespace, exactly one ``@``, a non-empty part before it, and a domain
    that contains a ``.`` but does not start or end with one.

    Args:
        raw: Email as typed.

    Returns:
        The normalized email.

    Raises:
        UserValidationError: ``email_too_long`` over 254 characters, or ``email_invalid``.
    """
    email = normalize_email(raw)
    if len(email) > EMAIL_MAX_LENGTH:
        raise UserValidationError(
            "email", "email_too_long", f"Email can be at most {EMAIL_MAX_LENGTH} characters"
        )
    local, at, domain = email.partition("@")
    valid = (
        bool(at)
        and bool(local)
        and "@" not in domain
        and not any(c.isspace() for c in email)
        and "." in domain
        and not domain.startswith(".")
        and not domain.endswith(".")
    )
    if not valid:
        raise UserValidationError("email", "email_invalid", "Enter a valid email address")
    return email


def validate_name(raw: str) -> str:
    """Trim a display name and check its length.

    Args:
        raw: Name as typed.

    Returns:
        The trimmed name.

    Raises:
        UserValidationError: ``name_required`` if blank, ``name_too_long`` over 100 characters.
    """
    name = raw.strip()
    if not name:
        raise UserValidationError("name", "name_required", "Name is required")
    if len(name) > NAME_MAX_LENGTH:
        raise UserValidationError(
            "name", "name_too_long", f"Name can be at most {NAME_MAX_LENGTH} characters"
        )
    return name


def validate_password(password: str) -> None:
    """Check a password's length, counted as typed (not trimmed), in code points.

    Args:
        password: Password as typed.

    Raises:
        UserValidationError: ``password_too_short`` under 8 or ``password_too_long`` over 128
            characters.
    """
    if len(password) < PASSWORD_MIN_LENGTH:
        raise UserValidationError(
            "password",
            "password_too_short",
            f"Password must be at least {PASSWORD_MIN_LENGTH} characters",
        )
    if len(password) > PASSWORD_MAX_LENGTH:
        raise UserValidationError(
            "password",
            "password_too_long",
            f"Password can be at most {PASSWORD_MAX_LENGTH} characters",
        )


@dataclass
class User:
    """A person with a PyTodo account.

    Attributes:
        id: Storage-assigned identifier; ``None`` until the user is stored.
        name: Trimmed display name, 1-100 characters.
        email: Normalized (trimmed, lowercased) unique email.
        password_hash: One-way protected password; never the password itself.
        created_at: Account creation time (Asia/Jakarta).
    """

    id: int | None
    name: str
    email: str
    password_hash: str
    created_at: datetime

    @classmethod
    def register(cls, name: str, email: str, password_hash: str) -> User:
        """Build a new user after validating the name and email.

        The password must be validated (``validate_password``) and hashed by the caller.

        Args:
            name: Name as typed.
            email: Email as typed.
            password_hash: Already-hashed password.

        Returns:
            A user without an ``id`` (assigned on storage).

        Raises:
            UserValidationError: If the name or email breaks a rule.
        """
        return cls(
            id=None,
            name=validate_name(name),
            email=validate_email(email),
            password_hash=password_hash,
            created_at=now(),
        )
