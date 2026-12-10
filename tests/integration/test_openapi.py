"""The generated OpenAPI spec exposes every documented operation (Constitution III)."""

import pytest
from fastapi.testclient import TestClient

from pytodo.adapters.security.scrypt_hasher import ScryptPasswordHasher
from pytodo.app import create_app

TODO_OPERATIONS = {
    ("/todos", "get"): {"200", "401"},
    ("/todos", "post"): {"201", "401", "422"},
    ("/todos/{todo_id}", "get"): {"200", "401", "404", "422"},
    ("/todos/{todo_id}", "patch"): {"200", "401", "404", "422"},
    ("/todos/{todo_id}", "delete"): {"204", "401", "404", "422"},
}
AUTH_OPERATIONS = {
    ("/auth/login", "post"): {"200", "401", "422"},
    ("/auth/me", "get"): {"200", "401"},
    ("/auth/signup", "post"): {"201", "409", "422"},
    ("/auth/logout", "post"): {"204"},
}
OPERATIONS = {**TODO_OPERATIONS, **AUTH_OPERATIONS}


@pytest.fixture(scope="module")
def spec(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "t.db"
    app = create_app(f"sqlite:///{db}", password_hasher=ScryptPasswordHasher(n=2**4))
    return TestClient(app).get("/openapi.json").json()


@pytest.mark.parametrize(("path", "method"), OPERATIONS)
def test_operation_documented(spec, path, method):
    op = spec["paths"][path][method]
    tag = "todos" if (path, method) in TODO_OPERATIONS else "auth"
    assert op["summary"] and op["description"] and op["tags"] == [tag]
    assert OPERATIONS[(path, method)] <= set(op["responses"])


@pytest.mark.parametrize(("path", "method"), TODO_OPERATIONS)
def test_todo_operations_need_the_session_cookie(spec, path, method):
    assert spec["paths"][path][method]["security"] == [{"sessionCookie": []}]


def test_session_cookie_scheme(spec):
    scheme = spec["components"]["securitySchemes"]["sessionCookie"]
    assert (scheme["type"], scheme["in"], scheme["name"]) == ("apiKey", "cookie", "pytodo_session")


def test_422_uses_contract_schema(spec):
    schema = spec["paths"]["/todos"]["post"]["responses"]["422"]["content"]["application/json"][
        "schema"
    ]
    assert schema["$ref"].endswith("ValidationErrorResponse")


def test_title_constraints_and_examples(spec):
    title = spec["components"]["schemas"]["TodoCreate"]["properties"]["title"]
    assert (title["minLength"], title["maxLength"]) == (1, 200)
    assert title["examples"] and title["description"]


def test_every_schema_field_has_description_and_example(spec):
    for name, schema in spec["components"]["schemas"].items():
        for field, prop in schema.get("properties", {}).items():
            assert prop.get("description"), f"{name}.{field} lacks a description"
            assert prop.get("examples") or "example" in prop, f"{name}.{field} lacks examples"


@pytest.mark.parametrize(("path", "method"), [("/todos", "post"), ("/todos/{todo_id}", "patch")])
def test_request_bodies_have_examples(spec, path, method):
    body = spec["paths"][path][method]["requestBody"]["content"]["application/json"]
    assert body["examples"]


def test_sign_up_constraints_and_examples(spec):
    props = spec["components"]["schemas"]["SignUpRequest"]["properties"]
    assert (props["name"]["minLength"], props["name"]["maxLength"]) == (1, 100)
    assert props["email"]["maxLength"] == 254
    assert (props["password"]["minLength"], props["password"]["maxLength"]) == (8, 128)
    assert all(props[f]["examples"] and props[f]["description"] for f in props)
