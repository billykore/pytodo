"""SQLAlchemy implementation of the ``TodoRepository`` port (outbound adapter)."""

from datetime import UTC, datetime

from sqlalchemy import ForeignKey, Select, String, select, update
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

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
    # NULL only for rows from before accounts, until the first sign-up claims them.
    # Added to existing databases by ``schema.upgrade_schema``; index name ix_todos_owner_id.
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True, default=None)


def to_db(value: datetime) -> datetime:
    """Convert an aware datetime to naive UTC for storage.

    Args:
        value: Timezone-aware datetime.

    Returns:
        The same instant as a naive UTC datetime.
    """
    return value.astimezone(UTC).replace(tzinfo=None)


def from_db(value: datetime) -> datetime:
    """Convert a stored naive-UTC datetime to Asia/Jakarta.

    Args:
        value: Naive UTC datetime read from the database.

    Returns:
        The same instant, timezone-aware in Asia/Jakarta.
    """
    return value.replace(tzinfo=UTC).astimezone(TIMEZONE)


def _to_domain(record: TodoRecord) -> Todo:
    return Todo(
        id=record.id,
        title=record.title,
        description=record.description,
        completed=record.completed,
        created_at=from_db(record.created_at),
        updated_at=from_db(record.updated_at),
        owner_id=record.owner_id,
    )


class SqlAlchemyTodoRepository:
    """Stores todos with SQLAlchemy, using one short-lived session per operation."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        """Create the repository.

        Args:
            sessions: Session factory; it must use ``expire_on_commit=False``.
        """
        self._sessions = sessions

    def add(self, todo: Todo) -> Todo:
        """Store a new todo.

        Args:
            todo: Todo whose ``id`` is ``None``.

        Returns:
            The stored todo with its assigned ``id``.
        """
        with self._sessions() as session:
            record = TodoRecord(
                title=todo.title,
                description=todo.description,
                completed=todo.completed,
                created_at=to_db(todo.created_at),
                updated_at=to_db(todo.updated_at),
                owner_id=todo.owner_id,
            )
            session.add(record)
            session.commit()
            return _to_domain(record)

    def get(self, owner_id: int, todo_id: int) -> Todo | None:
        """Look up one of an owner's todos.

        Args:
            owner_id: The user whose todo it must be.
            todo_id: Identifier to look up.

        Returns:
            The todo, or ``None`` if it does not exist or belongs to someone else.
        """
        with self._sessions() as session:
            record = session.scalars(_owned(owner_id).where(TodoRecord.id == todo_id)).first()
            return _to_domain(record) if record else None

    def list(self, owner_id: int) -> list[Todo]:
        """List an owner's todos.

        Args:
            owner_id: The user whose todos to list.

        Returns:
            Their todos, newest first (``created_at`` then ``id`` descending).
        """
        with self._sessions() as session:
            stmt = _owned(owner_id).order_by(TodoRecord.created_at.desc(), TodoRecord.id.desc())
            return [_to_domain(r) for r in session.scalars(stmt)]

    def update(self, todo: Todo) -> Todo:
        """Persist an already-stored todo's mutable fields.

        Args:
            todo: Stored todo (``id`` set) carrying the new values.

        Returns:
            The todo as now stored.

        Raises:
            LookupError: If no row with this ``id`` exists.
        """
        with self._sessions() as session:
            record = session.get(TodoRecord, todo.id)
            if record is None:
                raise LookupError(f"todo {todo.id} is not stored")
            record.title = todo.title
            record.description = todo.description
            record.completed = todo.completed
            record.updated_at = to_db(todo.updated_at)
            session.commit()
            return _to_domain(record)

    def delete(self, owner_id: int, todo_id: int) -> bool:
        """Remove one of an owner's todos.

        Args:
            owner_id: The user whose todo it must be.
            todo_id: Identifier to remove.

        Returns:
            ``True`` if it existed, belonged to the owner and was removed; ``False`` otherwise.
        """
        with self._sessions() as session:
            record = session.scalars(_owned(owner_id).where(TodoRecord.id == todo_id)).first()
            if record is None:
                return False
            session.delete(record)
            session.commit()
            return True

    def claim_unowned(self, owner_id: int) -> int:
        """Give every todo without an owner to a user in one atomic UPDATE (FR-017).

        Args:
            owner_id: The user receiving the todos.

        Returns:
            How many todos were claimed.
        """
        with self._sessions() as session:
            result = session.execute(
                update(TodoRecord).where(TodoRecord.owner_id.is_(None)).values(owner_id=owner_id)
            )
            session.commit()
            return result.rowcount


def _owned(owner_id: int) -> Select[tuple[TodoRecord]]:
    """Select the todos belonging to one owner."""
    return select(TodoRecord).where(TodoRecord.owner_id == owner_id)
