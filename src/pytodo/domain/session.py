"""The ``Session`` entity: proof that a user has logged in on one device."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

SESSION_IDLE_LIMIT: Final = timedelta(days=7)
"""A session expires once it has gone unused for this long (FR-010)."""


@dataclass
class Session:
    """One logged-in device.

    Attributes:
        id: Storage-assigned identifier; ``None`` until stored.
        user_id: The user this session belongs to.
        token_hash: Hex SHA-256 of the session token; the token itself is never stored.
        created_at: Login or sign-up time.
        last_used_at: Time of the last authenticated request.
    """

    id: int | None
    user_id: int
    token_hash: str
    created_at: datetime
    last_used_at: datetime

    def is_expired(self, at: datetime) -> bool:
        """Tell whether the session has been idle for the full limit.

        Args:
            at: The current time.

        Returns:
            ``True`` once ``at`` is 7 days or more after ``last_used_at``.
        """
        return at - self.last_used_at >= SESSION_IDLE_LIMIT
