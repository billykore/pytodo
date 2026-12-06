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
