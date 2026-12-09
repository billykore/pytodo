"""In-place schema upgrades for databases created by earlier versions (no migration tool)."""

from sqlalchemy import Engine, inspect, text


def upgrade_schema(engine: Engine) -> None:
    """Bring an existing database up to date. Safe to run on every start.

    Feature 004 adds ``todos.owner_id``. ``create_all`` never alters existing tables, so a
    database from before accounts gets the column (nullable, referencing ``users.id``) and
    its index here. Existing todos keep ``owner_id = NULL`` until the first sign-up claims
    them.

    Args:
        engine: Engine for the database; ``create_all`` must have run first.
    """
    inspector = inspect(engine)
    if not inspector.has_table("todos"):
        return
    if any(column["name"] == "owner_id" for column in inspector.get_columns("todos")):
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE todos ADD COLUMN owner_id INTEGER REFERENCES users(id)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_todos_owner_id ON todos (owner_id)"))
