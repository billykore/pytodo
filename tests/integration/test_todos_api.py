"""End-to-end HTTP tests against a temporary SQLite file."""

import time

import pytest
from fastapi.testclient import TestClient

from pytodo.adapters.persistence.sqlalchemy_repository import SqlAlchemyTodoRepository
from pytodo.app import create_app
from pytodo.domain.todo import Todo


@pytest.fixture
def db_url(tmp_path) -> str:
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def client(db_url, tmp_path):
    # No web app: results must not depend on whether the frontend has been built.
    with TestClient(create_app(db_url, web_dir=tmp_path / "no-web")) as c:
        yield c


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


def test_persists_across_restart(db_url):
    with TestClient(create_app(db_url)) as c1:
        make(c1, "keep me")
    with TestClient(create_app(db_url)) as c2:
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


def test_list_of_1000_is_fast(db_url):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    app = create_app(db_url)
    engine = create_engine(db_url)
    repo = SqlAlchemyTodoRepository(sessionmaker(engine, expire_on_commit=False))
    for i in range(1000):
        repo.add(Todo.create(f"todo {i}"))
    with TestClient(app) as c:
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
