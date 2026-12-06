"""The generated OpenAPI spec exposes every documented operation (Constitution III)."""

import pytest
from fastapi.testclient import TestClient

from pytodo.app import create_app

OPERATIONS = {
    ("/todos", "get"): {"200"},
    ("/todos", "post"): {"201", "422"},
    ("/todos/{todo_id}", "get"): {"200", "404", "422"},
    ("/todos/{todo_id}", "patch"): {"200", "404", "422"},
    ("/todos/{todo_id}", "delete"): {"204", "404", "422"},
}


@pytest.fixture(scope="module")
def spec(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "t.db"
    return TestClient(create_app(f"sqlite:///{db}")).get("/openapi.json").json()


@pytest.mark.parametrize(("path", "method"), OPERATIONS)
def test_operation_documented(spec, path, method):
    op = spec["paths"][path][method]
    assert op["summary"] and op["description"] and op["tags"] == ["todos"]
    assert OPERATIONS[(path, method)] <= set(op["responses"])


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
