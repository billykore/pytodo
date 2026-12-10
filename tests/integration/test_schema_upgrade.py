"""Upgrading a feature-001 database: todos gain an owner; the first sign-up claims them."""

import sqlite3

from fastapi.testclient import TestClient

from pytodo.app import create_app

# The todos table exactly as feature 001 created it (no owner_id).
OLD_SCHEMA = """
CREATE TABLE todos (
    id INTEGER NOT NULL,
    title VARCHAR(200) NOT NULL,
    description VARCHAR(2000),
    completed BOOLEAN NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    PRIMARY KEY (id)
)
"""


def make_old_database(path):
    with sqlite3.connect(path) as conn:
        conn.execute(OLD_SCHEMA)
        conn.executemany(
            "INSERT INTO todos (title, description, completed, created_at, updated_at) "
            "VALUES (?, NULL, 0, ?, ?)",
            [
                ("old a", "2026-12-06 09:00:00", "2026-12-06 09:00:00"),
                ("old b", "2026-12-07 09:00:00", "2026-12-07 09:00:00"),
            ],
        )


def test_upgrade_keeps_todos_and_first_sign_up_claims_them(tmp_path, hasher):
    path = tmp_path / "old.db"
    make_old_database(path)
    url = f"sqlite:///{path}"

    create_app(url, web_dir=tmp_path / "no-web", password_hasher=hasher)
    app = create_app(url, web_dir=tmp_path / "no-web", password_hasher=hasher)  # idempotent

    with sqlite3.connect(path) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(todos)")}
        indexes = {row[1] for row in conn.execute("PRAGMA index_list(todos)")}
        owners = [row[0] for row in conn.execute("SELECT owner_id FROM todos")]
    assert "owner_id" in columns
    assert "ix_todos_owner_id" in indexes
    assert owners == [None, None]

    def sign_up(client, name, email):
        body = {"name": name, "email": email, "password": "correct horse"}
        assert client.post("/auth/signup", json=body).status_code == 201

    with TestClient(app) as ana, TestClient(app) as bo:
        sign_up(ana, "Ana", "ana@example.com")
        assert [t["title"] for t in ana.get("/todos").json()] == ["old b", "old a"]
        sign_up(bo, "Bo", "bo@example.com")
        assert bo.get("/todos").json() == []
