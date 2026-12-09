"""SQLAlchemy implementation of the ``SessionRepository`` port (outbound adapter)."""

from datetime import datetime

from sqlalchemy import ForeignKey, String, delete, select
from sqlalchemy.orm import Mapped, mapped_column, sessionmaker
from sqlalchemy.orm import Session as DbSession

from pytodo.adapters.persistence.todo_repository import Base, from_db, to_db
from pytodo.domain.session import Session


class SessionRecord(Base):
    """ORM row for the ``sessions`` table. Only the token's hash is stored."""

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime]
    last_used_at: Mapped[datetime]


def _to_domain(record: SessionRecord) -> Session:
    return Session(
        id=record.id,
        user_id=record.user_id,
        token_hash=record.token_hash,
        created_at=from_db(record.created_at),
        last_used_at=from_db(record.last_used_at),
    )


class SqlAlchemySessionRepository:
    """Stores login sessions with SQLAlchemy, one short-lived DB session per operation."""

    def __init__(self, sessions: sessionmaker[DbSession]) -> None:
        """Create the repository.

        Args:
            sessions: Session factory; it must use ``expire_on_commit=False``.
        """
        self._sessions = sessions

    def add(self, session: Session) -> Session:
        """Store a new login session.

        Args:
            session: Session whose ``id`` is ``None``.

        Returns:
            The stored session with its assigned ``id``.
        """
        with self._sessions() as db:
            record = SessionRecord(
                user_id=session.user_id,
                token_hash=session.token_hash,
                created_at=to_db(session.created_at),
                last_used_at=to_db(session.last_used_at),
            )
            db.add(record)
            db.commit()
            return _to_domain(record)

    def get_by_token_hash(self, token_hash: str) -> Session | None:
        """Look up a session by the hash of its token.

        Args:
            token_hash: Hex SHA-256 of the token.

        Returns:
            The session, or ``None`` if there is none.
        """
        with self._sessions() as db:
            stmt = select(SessionRecord).where(SessionRecord.token_hash == token_hash)
            record = db.scalars(stmt).first()
            return _to_domain(record) if record else None

    def touch(self, session_id: int, at: datetime) -> None:
        """Record that a session was used.

        Args:
            session_id: Identifier of the session.
            at: New ``last_used_at``.
        """
        with self._sessions() as db:
            record = db.get(SessionRecord, session_id)
            if record is not None:
                record.last_used_at = to_db(at)
                db.commit()

    def delete(self, session_id: int) -> None:
        """Remove one session; does nothing if it does not exist.

        Args:
            session_id: Identifier of the session.
        """
        with self._sessions() as db:
            db.execute(delete(SessionRecord).where(SessionRecord.id == session_id))
            db.commit()

    def delete_expired(self, before: datetime) -> int:
        """Remove every session last used at or before a time.

        Args:
            before: Sessions with ``last_used_at <= before`` are removed.

        Returns:
            How many sessions were removed.
        """
        with self._sessions() as db:
            result = db.execute(
                delete(SessionRecord).where(SessionRecord.last_used_at <= to_db(before))
            )
            db.commit()
            return result.rowcount
