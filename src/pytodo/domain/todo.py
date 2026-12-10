"""The ``Todo`` entity and its business rules. Framework-free by design."""

from dataclasses import dataclass
from datetime import datetime
from typing import Final
from zoneinfo import ZoneInfo

from pytodo.domain.errors import TodoValidationError

TIMEZONE: Final = ZoneInfo("Asia/Jakarta")
"""Time zone in which all todo times are expressed (UTC+07:00)."""

TITLE_MAX_LENGTH: Final = 200
DESCRIPTION_MAX_LENGTH: Final = 2000


class _Unset:
    """Type of the ``UNSET`` sentinel (distinguishes "not provided" from ``None``)."""

    def __repr__(self) -> str:
        return "UNSET"


UNSET: Final = _Unset()
"""Sentinel meaning "leave this field unchanged" in ``Todo.update``."""


def now() -> datetime:
    """Return the current time as a timezone-aware Asia/Jakarta datetime."""
    return datetime.now(TIMEZONE)


def validate_title(title: str) -> str:
    """Trim a title and check its length.

    Args:
        title: Raw title.

    Returns:
        The trimmed title.

    Raises:
        TodoValidationError: If the trimmed title is empty or longer than 200 characters.
    """
    trimmed = title.strip()
    if not trimmed:
        raise TodoValidationError("title", "title must not be empty")
    if len(trimmed) > TITLE_MAX_LENGTH:
        raise TodoValidationError("title", f"title must be at most {TITLE_MAX_LENGTH} characters")
    return trimmed


def validate_description(description: str | None) -> str | None:
    """Check a description's length.

    Args:
        description: Description or ``None`` for no description.

    Returns:
        The description unchanged.

    Raises:
        TodoValidationError: If it is longer than 2,000 characters.
    """
    if description is not None and len(description) > DESCRIPTION_MAX_LENGTH:
        raise TodoValidationError(
            "description",
            f"description must be at most {DESCRIPTION_MAX_LENGTH} characters",
        )
    return description


@dataclass
class Todo:
    """One item on the user's todo list.

    Attributes:
        id: Storage-assigned identifier; ``None`` until the todo is stored.
        title: Trimmed, 1-200 characters.
        description: Optional details, up to 2,000 characters.
        completed: Whether the todo is done.
        created_at: Creation time (Asia/Jakarta), immutable.
        updated_at: Time of the last change (Asia/Jakarta).
        owner_id: The user the todo belongs to. ``None`` only for todos created before
            accounts existed and not yet claimed by the first sign-up.
    """

    id: int | None
    title: str
    description: str | None
    completed: bool
    created_at: datetime
    updated_at: datetime
    owner_id: int | None = None

    @classmethod
    def create(cls, owner_id: int, title: str, description: str | None = None) -> Todo:
        """Build a new, not-completed todo after validating its fields.

        Args:
            owner_id: The user the todo belongs to.
            title: Raw title; it is trimmed.
            description: Optional description.

        Returns:
            A todo without an ``id`` (assigned on storage).

        Raises:
            TodoValidationError: If the title or description breaks a rule.
        """
        created = now()
        return cls(
            id=None,
            title=validate_title(title),
            description=validate_description(description),
            completed=False,
            created_at=created,
            updated_at=created,
            owner_id=owner_id,
        )

    def update(
        self,
        title: str | _Unset = UNSET,
        description: str | None | _Unset = UNSET,
        completed: bool | _Unset = UNSET,
    ) -> None:
        """Apply a partial update in place.

        Fields left as ``UNSET`` are unchanged; ``description=None`` clears it.
        ``updated_at`` is refreshed only if a value actually changes. All fields are
        validated before any is applied, so a failed update changes nothing.

        Args:
            title: New title (trimmed), or ``UNSET`` to keep it.
            description: New description, ``None`` to clear it, or ``UNSET`` to keep it.
            completed: New completion status, or ``UNSET`` to keep it.

        Raises:
            TodoValidationError: If a provided title or description breaks a rule.
        """
        new_title = self.title if isinstance(title, _Unset) else validate_title(title)
        new_description = (
            self.description
            if isinstance(description, _Unset)
            else validate_description(description)
        )
        new_completed = self.completed if isinstance(completed, _Unset) else completed

        if (new_title, new_description, new_completed) == (
            self.title,
            self.description,
            self.completed,
        ):
            return
        self.title = new_title
        self.description = new_description
        self.completed = new_completed
        self.updated_at = now()
