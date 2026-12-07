# Implementation Plan: Personal Todo List Management

**Branch**: `001-todo-crud` | **Date**: 2026-12-06 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-todo-crud/spec.md`

## Summary

A single-user REST API to create, list, view, update and delete todos, with no login. Built as
ports and adapters: a framework-free domain (`Todo` + validation), an application service using a
`TodoRepository` port, a FastAPI inbound adapter that publishes the OpenAPI spec, and a
SQLAlchemy 2.0 outbound adapter storing todos in SQLite. See [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.14

**Primary Dependencies**: FastAPI 0.165 (with Pydantic 2, Uvicorn — already locked);
SQLAlchemy 2.0 (new, ORM)

**Storage**: SQLite file (default `./pytodo.db`, override with `PYTODO_DATABASE_URL`)

**Testing**: pytest; FastAPI `TestClient` (httpx) for integration tests

**Target Platform**: Local machine / Linux or macOS server

**Project Type**: web-service (REST API only; no frontend)

**Performance Goals**: List of up to 1,000 todos returned in < 1 s (SC-002)

**Constraints**: Single user; no authentication; data persists across restarts (FR-010);
times shown in Asia/Jakarta, UTC+07:00 (FR-012)

**Scale/Scope**: One user, ≤ ~1,000 todos, 5 endpoints

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|-----------|------|--------------|-------------|
| I. Hexagonal Architecture | Domain imports no FastAPI/SQLAlchemy; application depends only on domain + ports; adapters implement ports; one composition root | ✅ Planned | ✅ `domain/`, `application/`, `adapters/` split; ORM model separate from domain `Todo`; wiring only in `app.py` |
| II. Fully Documented Code | Docstrings + type hints on all public code; ports document their contract | ✅ Planned | ✅ Port contract specified in data-model.md; enforced in review |
| III. API Specification (OpenAPI) | Every endpoint has summary, description, tags, request/response models, documented errors; Pydantic models with descriptions + examples | ✅ Planned | ✅ contracts/openapi.yaml defines all 5 operations incl. 404/422; served at `/docs` |
| IV. Unit Testing | Unit tests for domain + use cases in `tests/unit/`, no real infrastructure | ✅ Planned | ✅ In-memory fake repository for service tests |
| Tech constraints | New runtime deps justified | ✅ | ✅ SQLAlchemy justified in research.md §1 |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-todo-crud/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── openapi.yaml     # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit-tasks - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
src/pytodo/
├── __init__.py                  # main(): runs uvicorn on the app (entry point `pytodo`)
├── app.py                       # composition root: create_app(), engine, wiring, error handlers
├── domain/
│   ├── __init__.py
│   ├── todo.py                  # Todo entity + validation rules
│   └── errors.py                # TodoNotFoundError, TodoValidationError
├── application/
│   ├── __init__.py
│   ├── ports.py                 # TodoRepository Protocol
│   └── todo_service.py          # TodoService: create/list/get/update/delete use cases
└── adapters/
    ├── __init__.py
    ├── http/
    │   ├── __init__.py
    │   ├── schemas.py           # Pydantic TodoCreate / TodoUpdate / TodoResponse / Error
    │   ├── handlers.py          # TodoHandler: one method per endpoint
    │   └── routes.py            # create_router(handler): URL table + OpenAPI metadata
    └── persistence/
        ├── __init__.py
        └── sqlalchemy_repository.py  # ORM model + SqlAlchemyTodoRepository

tests/
├── unit/
│   ├── fakes.py                 # InMemoryTodoRepository (test double for the port)
│   ├── test_todo.py             # domain rules
│   └── test_todo_service.py     # use cases
└── integration/
    └── test_todos_api.py        # HTTP + SQLite end to end via TestClient
```

**Structure Decision**: Single project, using the existing `src/pytodo` package (uv_build
layout). Folders map one-to-one to hexagonal layers; dependencies point inward
(`adapters` → `application` → `domain`). `app.py` is the only module that knows every layer.

## Complexity Tracking

No constitution violations to justify.
