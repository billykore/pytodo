"""SQLAlchemy implementation of the ``TodoRepository`` port (outbound adapter)."""

from datetime import UTC, datetime

from sqlalchemy import String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from pytodo.domain.todo import TIMEZONE, Todo


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class TodoRecord(Base):
    """ORM row for the ``todos`` table. Times are stored as naive UTC."""

    __tablename__ = "todos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(2000), default=None)
    completed: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]


def _to_db(value: datetime) -> datetime:
    """Convert an aware datetime to naive UTC for storage."""
    return value.astimezone(UTC).replace(tzinfo=None)


def _from_db(value: datetime) -> datetime:
    """Convert a stored naive-UTC datetime to Asia/Jakarta."""
    return value.replace(tzinfo=UTC).astimezone(TIMEZONE)


def _to_domain(record: TodoRecord) -> Todo:
    return Todo(
        id=record.id,
        title=record.title,
        description=record.description,
        completed=record.completed,
        created_at=_from_db(record.created_at),
        updated_at=_from_db(record.updated_at),
    )


class SqlAlchemyTodoRepository:
    """Stores todos through a SQLAlchemy ``Session`` (one session per request)."""

    def __init__(self, session: Session) -> None:
        """Create the repository.

        Args:
            session: Open session; every write is committed immediately.
        """
        self._session = session

    def add(self, todo: Todo) -> Todo:
        """Store a new todo.

        Args:
            todo: Todo whose ``id`` is ``None``.

        Returns:
            The stored todo with its assigned ``id``.
        """
        record = TodoRecord(
            title=todo.title,
            description=todo.description,
            completed=todo.completed,
            created_at=_to_db(todo.created_at),
            updated_at=_to_db(todo.updated_at),
        )
        self._session.add(record)
        self._session.commit()
        return _to_domain(record)

    def get(self, todo_id: int) -> Todo | None:
        """Look up one todo.

        Args:
            todo_id: Identifier to look up.

        Returns:
            The todo, or ``None`` if it does not exist.
        """
        record = self._session.get(TodoRecord, todo_id)
        return _to_domain(record) if record else None

    def list(self) -> list[Todo]:
        """List every todo.

        Returns:
            All todos, newest first (``created_at`` then ``id`` descending).
        """
        stmt = select(TodoRecord).order_by(TodoRecord.created_at.desc(), TodoRecord.id.desc())
        return [_to_domain(r) for r in self._session.scalars(stmt)]

    def update(self, todo: Todo) -> Todo:
        """Persist an already-stored todo's mutable fields.

        Args:
            todo: Stored todo (``id`` set) carrying the new values.

        Returns:
            The todo as now stored.

        Raises:
            LookupError: If no row with this ``id`` exists.
        """
        record = self._session.get(TodoRecord, todo.id)
        if record is None:
            raise LookupError(f"todo {todo.id} is not stored")
        record.title = todo.title
        record.description = todo.description
        record.completed = todo.completed
        record.updated_at = _to_db(todo.updated_at)
        self._session.commit()
        return _to_domain(record)

    def delete(self, todo_id: int) -> bool:
        """Remove a todo.

        Args:
            todo_id: Identifier to remove.

        Returns:
            ``True`` if it existed and was removed, ``False`` otherwise.
        """
        record = self._session.get(TodoRecord, todo_id)
        if record is None:
            return False
        self._session.delete(record)
        self._session.commit()
        return True
