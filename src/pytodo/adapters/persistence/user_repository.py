"""SQLAlchemy implementation of the ``UserRepository`` port (outbound adapter)."""

from datetime import datetime

from sqlalchemy import String, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from pytodo.adapters.persistence.todo_repository import Base, from_db, to_db
from pytodo.domain.errors import EmailTakenError
from pytodo.domain.user import User


class UserRecord(Base):
    """ORM row for the ``users`` table. Emails are stored normalized; times as naive UTC."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime]


def _to_domain(record: UserRecord) -> User:
    return User(
        id=record.id,
        name=record.name,
        email=record.email,
        password_hash=record.password_hash,
        created_at=from_db(record.created_at),
    )


class SqlAlchemyUserRepository:
    """Stores users with SQLAlchemy, using one short-lived session per operation."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        """Create the repository.

        Args:
            sessions: Session factory; it must use ``expire_on_commit=False``.
        """
        self._sessions = sessions

    def add(self, user: User) -> User:
        """Store a new user.

        Args:
            user: User whose ``id`` is ``None``.

        Returns:
            The stored user with its assigned ``id``.

        Raises:
            EmailTakenError: If the email's unique constraint is violated.
        """
        with self._sessions() as session:
            record = UserRecord(
                name=user.name,
                email=user.email,
                password_hash=user.password_hash,
                created_at=to_db(user.created_at),
            )
            session.add(record)
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise EmailTakenError() from exc
            return _to_domain(record)

    def get(self, user_id: int) -> User | None:
        """Look up a user by identifier.

        Args:
            user_id: Identifier to look up.

        Returns:
            The user, or ``None`` if it does not exist.
        """
        with self._sessions() as session:
            record = session.get(UserRecord, user_id)
            return _to_domain(record) if record else None

    def get_by_email(self, email: str) -> User | None:
        """Look up a user by normalized email.

        Args:
            email: Normalized email.

        Returns:
            The user, or ``None`` if no account has this email.
        """
        with self._sessions() as session:
            record = session.scalars(select(UserRecord).where(UserRecord.email == email)).first()
            return _to_domain(record) if record else None
