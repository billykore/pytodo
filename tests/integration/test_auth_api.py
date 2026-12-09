"""HTTP tests for /auth: sign-up, login, logout and the current user."""

import pytest
from fastapi.testclient import TestClient

LOGIN = {"email": "ana@example.com", "password": "correct horse"}


@pytest.fixture
def ana(make_user):
    return make_user()


def log_in(client, **body):
    return client.post("/auth/login", json={**LOGIN, **body})


# --- US1: log in ------------------------------------------------------------------------


def test_log_in_sets_session_cookie(client, ana):
    r = log_in(client, email=" Ana@Example.com ")
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "ana@example.com" and body["name"] == "Ana"
    assert "password_hash" not in body and "password" not in body
    cookie = r.headers["set-cookie"]
    for part in ("pytodo_session=", "HttpOnly", "SameSite=lax", "Path=/", "Max-Age=604800"):
        assert part in cookie
    assert "Secure" not in cookie


@pytest.mark.parametrize(
    "body",
    [
        {"password": "wrong horse"},
        {"email": "nobody@example.com"},
    ],
)
def test_failed_log_in_is_identical(client, ana, body):
    r = log_in(client, **body)
    assert r.status_code == 401
    assert r.json() == {"detail": "Email or password is incorrect"}
    assert "set-cookie" not in r.headers


@pytest.mark.parametrize(
    "body",
    [
        {"email": "", "password": "correct horse"},
        {"email": "ana@example.com", "password": ""},
        {**LOGIN, "extra": 1},
    ],
)
def test_log_in_rejects_malformed_body(client, body):
    assert client.post("/auth/login", json=body).status_code == 422


def test_422_never_echoes_the_password(client):
    secret = "my-secret-password"
    for body in ({"password": secret}, {"email": "a@b.co", "password": secret + "x" * 120}):
        r = client.post("/auth/login", json=body)
        assert r.status_code == 422
        assert secret not in r.text
        assert all(set(item) == {"loc", "msg", "type"} for item in r.json()["detail"])


def test_me(client, ana):
    r = client.get("/auth/me")
    assert r.status_code == 401 and r.json() == {"detail": "Not authenticated"}
    log_in(client)
    r = client.get("/auth/me")
    assert r.status_code == 200 and r.json()["email"] == "ana@example.com"
    assert "Max-Age=604800" in r.headers["set-cookie"]  # renewed on use


def test_no_store_on_user_data(client, ana):
    responses = [log_in(client), client.get("/auth/me"), client.get("/todos")]
    assert all(r.headers["cache-control"] == "no-store" for r in responses)


def test_unknown_cookie_is_refused(app, ana):
    with TestClient(app, cookies={"pytodo_session": "forged"}) as c:
        r = c.get("/auth/me")
    assert r.status_code == 401


# --- US2: sign up -----------------------------------------------------------------------

SIGN_UP = {"name": "Ana", "email": "Ana@Example.com", "password": "correct horse"}


def sign_up(client, **body):
    return client.post("/auth/signup", json={**SIGN_UP, **body})


def test_sign_up_logs_in(client):
    r = sign_up(client)
    assert r.status_code == 201
    assert r.json()["email"] == "ana@example.com" and r.json()["name"] == "Ana"
    assert "pytodo_session=" in r.headers["set-cookie"]
    assert client.get("/auth/me").json()["email"] == "ana@example.com"


def test_duplicate_email_any_case(client):
    sign_up(client)
    r = sign_up(client, email="ana@EXAMPLE.com", name="Other")
    assert r.status_code == 409
    assert r.json() == {"detail": "An account with this email already exists"}


@pytest.mark.parametrize(
    ("body", "field", "type_"),
    [
        ({"name": "   "}, "name", "name_required"),
        ({"email": "bo@example"}, "email", "email_invalid"),
        ({"password": "Pw7!xyz"}, "password", "string_too_short"),
        ({"password": "x" * 129}, "password", "string_too_long"),
    ],
)
def test_sign_up_validation(client, body, field, type_):
    r = sign_up(client, **body)
    assert r.status_code == 422
    [item] = r.json()["detail"]
    assert item["loc"][-1] == field and item["type"] == type_
    if "password" in body:
        assert body["password"] not in r.text


def test_password_is_stored_hashed(client, db_url):
    from sqlalchemy import create_engine, text

    sign_up(client)
    engine = create_engine(db_url)
    with engine.connect() as conn:
        stored = conn.execute(text("SELECT password_hash FROM users")).scalar_one()
    engine.dispose()
    assert stored.startswith("scrypt$") and "correct horse" not in stored


def test_new_user_can_log_in(app, client):
    sign_up(client)
    with TestClient(app) as other:
        r = other.post(
            "/auth/login", json={"email": "ana@example.com", "password": "correct horse"}
        )
    assert r.status_code == 200


# --- US3: log out -----------------------------------------------------------------------


def test_log_out_ends_only_this_device(app, client, ana):
    log_in(client)
    with TestClient(app) as phone:
        log_in(phone)
        r = client.post("/auth/logout")
        assert r.status_code == 204
        assert "pytodo_session=" in r.headers["set-cookie"]
        assert "Max-Age=0" in r.headers["set-cookie"]
        assert phone.get("/todos").status_code == 200
    assert client.get("/todos").status_code == 401


def test_old_cookie_is_refused_after_log_out(app, client, ana):
    token = log_in(client).cookies["pytodo_session"]
    client.post("/auth/logout")
    with TestClient(app, cookies={"pytodo_session": token}) as replay:
        assert replay.get("/todos").status_code == 401


def test_log_out_without_cookie(client):
    assert client.post("/auth/logout").status_code == 204
