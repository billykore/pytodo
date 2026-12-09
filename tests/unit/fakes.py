"""In-memory test doubles for the application ports."""

from dataclasses import replace
from datetime import datetime, timedelta

from pytodo.domain.errors import EmailTakenError
from pytodo.domain.session import Session
from pytodo.domain.todo import TIMEZONE, Todo
from pytodo.domain.user import User


class InMemoryTodoRepository:
    """Dict-backed repository that stores copies, like a real database would."""

    def __init__(self) -> None:
        self._items: dict[int, Todo] = {}
        self._next_id = 1

    def add(self, todo: Todo) -> Todo:
        stored = replace(todo, id=self._next_id)
        self._next_id += 1
        self._items[stored.id] = stored
        return replace(stored)

    def get(self, owner_id: int, todo_id: int) -> Todo | None:
        item = self._items.get(todo_id)
        return replace(item) if item and item.owner_id == owner_id else None

    def list(self, owner_id: int) -> list[Todo]:
        mine = [t for t in self._items.values() if t.owner_id == owner_id]
        items = sorted(mine, key=lambda t: (t.created_at, t.id), reverse=True)
        return [replace(t) for t in items]

    def update(self, todo: Todo) -> Todo:
        self._items[todo.id] = replace(todo)
        return replace(todo)

    def delete(self, owner_id: int, todo_id: int) -> bool:
        item = self._items.get(todo_id)
        if item is None or item.owner_id != owner_id:
            return False
        del self._items[todo_id]
        return True

    def claim_unowned(self, owner_id: int) -> int:
        unowned = [i for i, t in self._items.items() if t.owner_id is None]
        for i in unowned:
            self._items[i] = replace(self._items[i], owner_id=owner_id)
        return len(unowned)


class InMemoryUserRepository:
    """Dict-backed user repository; ``add`` enforces unique emails."""

    def __init__(self) -> None:
        self.items: dict[int, User] = {}
        self._next_id = 1

    def add(self, user: User) -> User:
        if any(u.email == user.email for u in self.items.values()):
            raise EmailTakenError()
        stored = replace(user, id=self._next_id)
        self._next_id += 1
        self.items[stored.id] = stored
        return replace(stored)

    def get(self, user_id: int) -> User | None:
        item = self.items.get(user_id)
        return replace(item) if item else None

    def get_by_email(self, email: str) -> User | None:
        return next((replace(u) for u in self.items.values() if u.email == email), None)


class InMemorySessionRepository:
    """Dict-backed session repository; ``items`` is exposed for assertions."""

    def __init__(self) -> None:
        self.items: dict[int, Session] = {}
        self._next_id = 1

    def add(self, session: Session) -> Session:
        stored = replace(session, id=self._next_id)
        self._next_id += 1
        self.items[stored.id] = stored
        return replace(stored)

    def get_by_token_hash(self, token_hash: str) -> Session | None:
        return next((replace(s) for s in self.items.values() if s.token_hash == token_hash), None)

    def touch(self, session_id: int, at: datetime) -> None:
        if session_id in self.items:
            self.items[session_id] = replace(self.items[session_id], last_used_at=at)

    def delete(self, session_id: int) -> None:
        self.items.pop(session_id, None)

    def delete_expired(self, before: datetime) -> int:
        stale = [i for i, s in self.items.items() if s.last_used_at <= before]
        for i in stale:
            del self.items[i]
        return len(stale)


class FakePasswordHasher:
    """Readable, instant "hash" that records every call."""

    def __init__(self) -> None:
        self.hash_calls: list[str] = []
        self.verify_calls: list[tuple[str, str]] = []

    def hash(self, password: str) -> str:
        self.hash_calls.append(password)
        return "fake$" + password

    def verify(self, password: str, password_hash: str) -> bool:
        self.verify_calls.append((password, password_hash))
        return password_hash == "fake$" + password


class FakeClock:
    """Controllable clock: call it for the current time, ``advance`` to move it."""

    def __init__(self) -> None:
        self.now = datetime(2026, 12, 8, 9, 0, tzinfo=TIMEZONE)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta
