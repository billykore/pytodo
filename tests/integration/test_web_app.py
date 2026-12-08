"""The built web app is served at "/" without changing the API."""

from fastapi.testclient import TestClient

from pytodo.app import create_app


def make_client(tmp_path, web_dir):
    return TestClient(create_app(f"sqlite:///{tmp_path / 'test.db'}", web_dir=web_dir))


def test_serves_web_app_and_keeps_api(tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<!doctype html><title>PyTodo</title>")

    with make_client(tmp_path, web) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert "<title>PyTodo</title>" in page.text
        assert page.headers["content-type"].startswith("text/html")

        assert client.post("/todos", json={"title": "Buy milk"}).status_code == 201
        assert [t["title"] for t in client.get("/todos").json()] == ["Buy milk"]
        assert client.get("/todos/999").json() == {"detail": "Todo 999 not found"}

        schema = client.get("/openapi.json").json()
        assert "/" not in schema["paths"]
        assert client.get("/docs").status_code == 200


def test_no_web_app_when_not_built(tmp_path):
    with make_client(tmp_path, tmp_path / "missing") as client:
        assert client.get("/").status_code == 404
        assert client.get("/todos").status_code == 200
