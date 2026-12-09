"""End-to-end HTTP tests against a temporary SQLite file."""

import time

import pytest
from fastapi.testclient import TestClient

from pytodo.adapters.persistence.todo_repository import SqlAlchemyTodoRepository
from pytodo.app import create_app
from pytodo.domain.todo import Todo


@pytest.fixture(autouse=True)
def logged_in(client, make_user):
    user = make_user()
    log_in(client)
    return user


def log_in(client):
    r = client.post("/auth/login", json={"email": "ana@example.com", "password": "correct horse"})
    assert r.status_code == 200


def make(client, title="Buy milk", **extra):
    return client.post("/todos", json={"title": title, **extra})


# --- US1: create / list / get ---------------------------------------------------------


def test_list_empty(client):
    r = client.get("/todos")
    assert r.status_code == 200 and r.json() == []


def test_create_returns_todo_with_jakarta_time(client):
    r = make(client, "  Buy milk  ", description="2 litres")
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "Buy milk"
    assert body["description"] == "2 litres"
    assert body["completed"] is False
    assert body["id"] == 1
    assert body["created_at"].endswith("+07:00")
    assert body["updated_at"] == body["created_at"]


def test_list_newest_first(client):
    make(client, "a")
    make(client, "b")
    assert [t["title"] for t in client.get("/todos").json()] == ["b", "a"]


def test_get_one_and_404(client):
    make(client)
    assert client.get("/todos/1").json()["title"] == "Buy milk"
    r = client.get("/todos/999")
    assert r.status_code == 404 and r.json() == {"detail": "Todo 999 not found"}


@pytest.mark.parametrize("title", ["", "   ", "a" * 201])
def test_create_invalid_title_422(client, title):
    r = make(client, title)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"][-1] == "title"
    assert client.get("/todos").json() == []


def test_title_200_plus_padding_is_accepted(client):
    assert make(client, " " + "a" * 200 + " ").status_code == 201


def test_description_too_long_422(client):
    r = make(client, "x", description="d" * 2001)
    assert r.status_code == 422 and r.json()["detail"][0]["loc"][-1] == "description"


def test_persists_across_restart(db_url, hasher):
    with TestClient(create_app(db_url, password_hasher=hasher)) as c1:
        log_in(c1)
        make(c1, "keep me")
    with TestClient(create_app(db_url, password_hasher=hasher)) as c2:
        log_in(c2)
        assert [t["title"] for t in c2.get("/todos").json()] == ["keep me"]


def test_domain_validation_error_uses_validation_shape(client):
    # Reach the domain-error handler directly (HTTP schema normally catches this first).
    from pytodo.domain.errors import TodoValidationError

    app = client.app

    @app.get("/_boom")
    def boom():
        raise TodoValidationError("title", "bad")

    r = client.get("/_boom")
    assert r.status_code == 422
    assert r.json() == {"detail": [{"loc": ["body", "title"], "msg": "bad", "type": "value_error"}]}


def test_list_of_1000_is_fast(db_url, app, logged_in):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(db_url)
    repo = SqlAlchemyTodoRepository(sessionmaker(engine, expire_on_commit=False))
    for i in range(1000):
        repo.add(Todo.create(logged_in.id, f"todo {i}"))
    with TestClient(app) as c:
        log_in(c)
        start = time.perf_counter()
        r = c.get("/todos")
        elapsed = time.perf_counter() - start
    assert len(r.json()) == 1000
    assert elapsed < 1.0


# --- US2: update ----------------------------------------------------------------------


def test_patch_toggle_completed_both_ways(client):
    make(client)
    assert client.patch("/todos/1", json={"completed": True}).json()["completed"] is True
    assert client.patch("/todos/1", json={"completed": False}).json()["completed"] is False


def test_patch_title_keeps_completed_and_refreshes_updated_at(client):
    created = make(client).json()
    client.patch("/todos/1", json={"completed": True})
    r = client.patch("/todos/1", json={"title": "Buy oat milk"}).json()
    assert r["title"] == "Buy oat milk" and r["completed"] is True
    assert r["created_at"] == created["created_at"]
    assert r["updated_at"] > created["updated_at"]


def test_patch_null_description_clears(client):
    make(client, description="x")
    assert client.patch("/todos/1", json={"description": None}).json()["description"] is None


def test_patch_empty_body_is_noop(client):
    created = make(client).json()
    r = client.patch("/todos/1", json={})
    assert r.status_code == 200 and r.json() == created


def test_patch_404(client):
    r = client.patch("/todos/999", json={"completed": True})
    assert r.status_code == 404 and r.json() == {"detail": "Todo 999 not found"}


@pytest.mark.parametrize(
    "body", [{"title": ""}, {"title": "  "}, {"title": None}, {"completed": None}, {"bogus": 1}]
)
def test_patch_invalid_422_and_unchanged(client, body):
    make(client)
    assert client.patch("/todos/1", json=body).status_code == 422
    assert client.get("/todos/1").json()["title"] == "Buy milk"


# --- US3: delete ----------------------------------------------------------------------


def test_delete_then_404(client):
    make(client, "a")
    make(client, "b")
    assert client.delete("/todos/1").status_code == 204
    assert client.get("/todos/1").status_code == 404
    assert [t["title"] for t in client.get("/todos").json()] == ["b"]
    assert client.delete("/todos/1").status_code == 404


# --- 004 US1: a session is required ---------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/todos"),
        ("post", "/todos"),
        ("get", "/todos/1"),
        ("patch", "/todos/1"),
        ("delete", "/todos/1"),
    ],
)
def test_requires_session(app, method, path):
    with TestClient(app) as anonymous:
        kwargs = {"json": {"title": "x"}} if method in ("post", "patch") else {}
        r = getattr(anonymous, method)(path, **kwargs)
    assert r.status_code == 401 and r.json() == {"detail": "Not authenticated"}


def test_ended_session_is_refused_and_cookie_cleared(client, db_url):
    from sqlalchemy import create_engine, text

    engine = create_engine(db_url)
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM sessions"))
    engine.dispose()
    r = client.get("/todos")
    assert r.status_code == 401
    assert "pytodo_session=" in r.headers["set-cookie"]
    assert "Max-Age=0" in r.headers["set-cookie"]


# --- 004 US4: each user sees only their own todos -------------------------------------


@pytest.fixture
def bo(app):
    with TestClient(app) as c:
        r = c.post(
            "/auth/signup",
            json={"name": "Bo", "email": "bo@example.com", "password": "12345678"},
        )
        assert r.status_code == 201
        yield c


def test_other_user_cannot_see_or_change_a_todo(client, bo):
    todo_id = make(client, "Pay rent").json()["id"]
    assert bo.get("/todos").json() == []
    for r in (
        bo.get(f"/todos/{todo_id}"),
        bo.patch(f"/todos/{todo_id}", json={"title": "hijacked"}),
        bo.delete(f"/todos/{todo_id}"),
    ):
        assert r.status_code == 404
        assert r.json() == {"detail": f"Todo {todo_id} not found"}
    assert client.get(f"/todos/{todo_id}").json()["title"] == "Pay rent"


def test_new_todo_belongs_to_its_creator(client, bo):
    created = make(bo, "Bo's todo").json()
    assert "owner_id" not in created
    assert [t["title"] for t in bo.get("/todos").json()] == ["Bo's todo"]
    assert client.get("/todos").json() == []
