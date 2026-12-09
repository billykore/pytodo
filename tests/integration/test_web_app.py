"""The built web app is served at "/" without changing the API."""

from fastapi.testclient import TestClient

from pytodo.app import create_app


def make_client(db_url, web_dir, hasher):
    return TestClient(create_app(db_url, web_dir=web_dir, password_hasher=hasher))


def test_serves_web_app_and_keeps_api(tmp_path, db_url, hasher, make_user):
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<!doctype html><title>PyTodo</title>")

    make_user()
    with make_client(db_url, web, hasher) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert "<title>PyTodo</title>" in page.text
        assert page.headers["content-type"].startswith("text/html")

        login = {"email": "ana@example.com", "password": "correct horse"}
        assert client.post("/auth/login", json=login).status_code == 200
        assert client.post("/todos", json={"title": "Buy milk"}).status_code == 201
        assert [t["title"] for t in client.get("/todos").json()] == ["Buy milk"]
        assert client.get("/todos/999").json() == {"detail": "Todo 999 not found"}

        schema = client.get("/openapi.json").json()
        assert "/" not in schema["paths"]
        assert client.get("/docs").status_code == 200


def test_no_web_app_when_not_built(tmp_path, db_url, hasher):
    with make_client(db_url, tmp_path / "missing", hasher) as client:
        assert client.get("/").status_code == 404
        # Still answered by the API (now login-protected), not by static files.
        assert client.get("/todos").json() == {"detail": "Not authenticated"}
