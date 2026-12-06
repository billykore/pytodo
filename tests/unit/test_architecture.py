"""Hexagonal dependency rule: domain and application never import frameworks."""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).parents[2] / "src" / "pytodo"
FORBIDDEN = {"fastapi", "pydantic", "sqlalchemy", "starlette", "uvicorn"}


def imported_roots(path: Path) -> set[str]:
    roots = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


@pytest.mark.parametrize("layer", ["domain", "application"])
def test_inner_layers_are_framework_free(layer):
    for path in (SRC / layer).glob("*.py"):
        assert not imported_roots(path) & FORBIDDEN, path


def test_inner_layers_do_not_import_adapters():
    for layer in ("domain", "application"):
        for path in (SRC / layer).glob("*.py"):
            assert "pytodo.adapters" not in path.read_text(), path


def test_http_adapter_does_not_import_persistence():
    for path in (SRC / "adapters" / "http").glob("*.py"):
        assert "adapters.persistence" not in path.read_text(), path
