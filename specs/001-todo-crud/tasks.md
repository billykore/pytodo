---

description: "Task list for Personal Todo List Management"
---

# Tasks: Personal Todo List Management

**Input**: Design documents from `/specs/001-todo-crud/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/openapi.yaml, quickstart.md

**Tests**: Unit tests are MANDATORY for every user story (Constitution Principle IV). One HTTP + SQLite integration test module is included per the plan (`tests/integration/test_todos_api.py`).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

**Constitution reminders** (apply to every task): hexagonal dependency direction (adapters → application → domain; domain/application never import FastAPI or SQLAlchemy); docstrings and type hints on every public module/class/function (Principle II); every endpoint documented in OpenAPI with summary, description, tags, request/response models, examples, and 404/422 responses (Principle III).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1, US2, US3)

## Path Conventions

Single project, `src/pytodo/` package and `tests/` at repository root (see plan.md → Source Code).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and package skeleton

- [X] T001 Add SQLAlchemy as a runtime dependency (`uv add "sqlalchemy>=2.0"`), updating pyproject.toml and uv.lock
- [X] T002 [P] Create empty, docstring-only package files `__init__.py` in src/pytodo/domain/, src/pytodo/application/, src/pytodo/adapters/, src/pytodo/adapters/http/, src/pytodo/adapters/persistence/
- [X] T003 [P] Create directories tests/unit/ and tests/integration/ and configure pytest in pyproject.toml (`[tool.pytest.ini_options]` with `testpaths = ["tests"]` and `pythonpath = ["src"]` if needed)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Domain model, port, persistence adapter, and app wiring that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Create domain errors `TodoNotFoundError(todo_id)` (message "Todo {id} not found") and `TodoValidationError(field, message)` in src/pytodo/domain/errors.py, fully documented
- [X] T005 Create the `Todo` entity in src/pytodo/domain/todo.py: dataclass with `id`, `title`, `description`, `completed`, `created_at`, `updated_at`; a `now()` helper returning timezone-aware Asia/Jakarta time (`zoneinfo.ZoneInfo("Asia/Jakarta")`); a `Todo.create(title, description)` factory that trims the title and enforces title 1–200 chars and description ≤ 2,000 chars (raising `TodoValidationError`, see data-model.md); no framework imports (depends on T004)
- [X] T006 [P] Define the `TodoRepository` Protocol (`add`, `get`, `list`, `update`, `delete` per data-model.md "Port" table, with contract docstrings) in src/pytodo/application/ports.py (depends on T005)
- [X] T007 [P] Create `InMemoryTodoRepository` test double implementing the port (auto-increment ids, newest-first `list`) in tests/unit/fakes.py (depends on T006)
- [X] T008 Implement the SQLAlchemy 2.0 ORM model `TodoRecord` (table `todos`, columns per data-model.md "Storage mapping", naive UTC datetimes) and `SqlAlchemyTodoRepository` implementing all five port operations, converting UTC ⇄ Asia/Jakarta on read/write and ordering `list` by `created_at` desc, `id` desc, in src/pytodo/adapters/persistence/sqlalchemy_repository.py (depends on T006)
- [X] T009 [P] Create Pydantic schemas `TodoCreate`, `TodoUpdate`, `TodoResponse`, `ErrorResponse` with field descriptions, length constraints (title 1–200, description ≤ 2,000), examples, `extra="forbid"` for requests, and `TodoResponse.from_domain` in src/pytodo/adapters/http/schemas.py (depends on T005)
- [X] T010 Create the composition root in src/pytodo/app.py: `create_app(database_url=None)` reading `PYTODO_DATABASE_URL` (default `sqlite:///./pytodo.db`), engine with `check_same_thread=False`, `Base.metadata.create_all()`, per-request session dependency, FastAPI app metadata (title "PyTodo API", description, version, `todos` tag), exception handlers mapping `TodoNotFoundError` → 404 `{"detail": "Todo <id> not found"}` and `TodoValidationError` → 422 in the same body shape as FastAPI validation errors, `{"detail":[{"loc":["body","<field>"],"msg":"<message>","type":"value_error"}]}` (matches `ValidationErrorResponse` in contracts/openapi.yaml; needed because a whitespace-only title passes Pydantic's `minLength` and is rejected by the domain). Do not mount the router here; that happens in T016 (depends on T008, T009)
- [X] T011 Replace `main()` in src/pytodo/__init__.py so the `pytodo` script runs `uvicorn` on the app from `create_app()` at 127.0.0.1:8000 (depends on T010)
- [X] T012 [P] Create unit tests for domain creation rules (trim title, empty/whitespace title, title 200 vs 201 chars, description 2,000 vs 2,001 chars, timestamps are Asia/Jakarta `+07:00`, `completed` false by default) in tests/unit/test_todo.py (depends on T005)

**Checkpoint**: Foundation ready — user story implementation can begin

---

## Phase 3: User Story 1 - Create and view todos (Priority: P1) 🎯 MVP

**Goal**: User can create a todo and see the list (newest first) and a single todo.

**Independent Test**: `POST /todos` several times, `GET /todos` shows them newest first, not completed; empty list returns `[]`; empty title is rejected with 422 and nothing is stored (quickstart scenarios 1–4).

### Tests for User Story 1 (unit tests MANDATORY)

- [X] T013 [P] [US1] Unit tests for `TodoService.create`, `list`, `get` (success, newest-first ordering, empty list, invalid title/description raises `TodoValidationError`, unknown id raises `TodoNotFoundError`) using the fake repository in tests/unit/test_todo_service.py (depends on T007)
- [X] T014 [P] [US1] Integration tests for `POST /todos`, `GET /todos`, `GET /todos/{id}` against a temporary SQLite file via `TestClient` (201 + `+07:00` timestamps, trimmed title, 422 for empty, whitespace-only (domain-rejected) and over-length titles, each with `detail[0].loc` ending in `title`, 404, empty list, persistence across a second `create_app` on the same file — FR-010, and `GET /todos` with 1,000 seeded todos responding in under 1 second — SC-002) in tests/integration/test_todos_api.py (depends on T010; passes once T016 is done)

### Implementation for User Story 1

- [X] T015 [US1] Create `TodoService` with `create`, `list`, `get` (raising `TodoNotFoundError` for a missing id) in src/pytodo/application/todo_service.py, depending only on the domain and the `TodoRepository` port (depends on T006)
- [X] T016 [US1] Add `POST /todos` (201), `GET /todos`, `GET /todos/{todo_id}` routes with `operation_id`, summary, description, tags, `response_model`, and documented 404/422 `responses` per contracts/openapi.yaml in src/pytodo/adapters/http/routes.py, taking its `TodoService` through a `get_service` placeholder dependency that routes.py never implements (it MUST NOT import anything from src/pytodo/adapters/persistence/). In src/pytodo/app.py (the composition root) mount the router and override `get_service` with a factory building `TodoService(SqlAlchemyTodoRepository(session))` from the per-request session (Constitution I: wiring only in the composition root) (depends on T010, T015)

**Checkpoint**: Story 1 works end to end and is demoable as the MVP

---

## Phase 4: User Story 2 - Update a todo (Priority: P2)

**Goal**: User can change title/description and mark a todo completed or not completed.

**Independent Test**: Create a todo, `PATCH` its title and `completed`, `GET` it and see the changes with a refreshed `updated_at`; unknown id → 404; blank title → 422 and unchanged (quickstart scenarios 5–7).

### Tests for User Story 2 (unit tests MANDATORY)

- [X] T017 [P] [US2] Unit tests for `Todo.update` (partial updates, `description=None` clears, unset fields unchanged, same validation as create, no-change update succeeds, `updated_at` refreshed only when a field value actually changes (setting a field to its current value is a no-change update), `created_at` immutable) in tests/unit/test_todo.py (depends on T012)
- [X] T018 [P] [US2] Unit tests for `TodoService.update` (success, unknown id raises `TodoNotFoundError`, invalid title leaves stored todo unchanged) in tests/unit/test_todo_service.py (depends on T013)
- [X] T019 [P] [US2] Integration tests for `PATCH /todos/{id}` (completed toggle both ways, title change keeps `completed`, `description: null` clears, empty body no-op, 404, 422) in tests/integration/test_todos_api.py (depends on T014)

### Implementation for User Story 2

- [X] T020 [US2] Add `Todo.update(title, description, completed)` supporting a sentinel for "not provided", reusing the creation validation, refreshing `updated_at` with the Jakarta clock, in src/pytodo/domain/todo.py (depends on T005)
- [X] T021 [US2] Add `TodoService.update(todo_id, **fields)` (get → `Todo.update` → `repository.update`, raising `TodoNotFoundError` if absent) in src/pytodo/application/todo_service.py (depends on T015, T020)
- [X] T022 [US2] Add `PATCH /todos/{todo_id}` using only fields present in the body (`model_fields_set`), with OpenAPI summary, description, example, and 404/422 responses in src/pytodo/adapters/http/routes.py (depends on T016, T021)

**Checkpoint**: Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Delete a todo (Priority: P3)

**Goal**: User can permanently remove a todo.

**Independent Test**: Create two todos, `DELETE` one → 204, `GET /todos` lists only the other; deleting again → 404 (quickstart scenarios 8–9).

### Tests for User Story 3 (unit tests MANDATORY)

- [X] T023 [P] [US3] Unit tests for `TodoService.delete` (success removes it from `list`, unknown/already-deleted id raises `TodoNotFoundError`) in tests/unit/test_todo_service.py (depends on T018)
- [X] T024 [P] [US3] Integration tests for `DELETE /todos/{id}` (204, subsequent GET 404, second DELETE 404, other todos untouched) in tests/integration/test_todos_api.py (depends on T019)

### Implementation for User Story 3

- [X] T025 [US3] Add `TodoService.delete(todo_id)` raising `TodoNotFoundError` when the repository reports nothing removed in src/pytodo/application/todo_service.py (depends on T021)
- [X] T026 [US3] Add `DELETE /todos/{todo_id}` (204, no body) with OpenAPI summary, description, and 404/422 responses in src/pytodo/adapters/http/routes.py (depends on T022, T025)

**Checkpoint**: All three stories work independently

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T027 [P] Verify the generated `/openapi.json` matches specs/001-todo-crud/contracts/openapi.yaml (operations, status codes, constraints, examples) and add a test asserting the five operations and their 404/422 responses exist in tests/integration/test_openapi.py
- [X] T028 [P] Documentation audit (Principle II): confirm every public module, class, function, and method in src/pytodo/ has a docstring and type hints; fix gaps
- [X] T029 [P] Architecture check (Principle I): confirm nothing under src/pytodo/domain/ or src/pytodo/application/ imports `fastapi`, `pydantic`, or `sqlalchemy` (e.g., a grep-based test in tests/unit/test_architecture.py)
- [X] T030 [P] Write README.md: project overview, how to install (`uv sync`), run (`uv run pytodo`), test (`uv run pytest`), config (`PYTODO_DATABASE_URL`), and link to `/docs`
- [X] T031 Run all quickstart.md scenarios (1–10) against the running server, including the restart check, and fix any discrepancies

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **User Stories (Phases 3–5)**: depend on Foundational; then in priority order P1 → P2 → P3 (US2 and US3 extend the same service and routes files, so they are best done sequentially even though they are independently testable)
- **Polish (Phase 6)**: after all stories

### Within Foundational

T004 → T005 → (T006, T009, T012) → (T007, T008) → T010 → T011

### Within Each Story

Unit tests → domain → service → route; unit tests should be written first and seen to fail where practical.

### Parallel Opportunities

- Setup: T002 ∥ T003
- Foundational: T004 ∥; after T005: T006 ∥ T009 ∥ T012; after T006: T007 ∥ T008
- US1: T013 ∥ T014 (different files)
- US2: T017 ∥ T018 ∥ T019; US3: T023 ∥ T024
- Polish: T027–T030 all in parallel

## Parallel Example: User Story 1

```text
Task: "Unit tests for TodoService create/list/get in tests/unit/test_todo_service.py"
Task: "Integration tests for POST/GET /todos in tests/integration/test_todos_api.py"
```

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 → Phase 2 → Phase 3
2. **STOP and VALIDATE**: quickstart scenarios 1–4 and 10; `/docs` shows the three US1 endpoints
3. Demo

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. + US1 → create/list/get (MVP)
3. + US2 → update/complete
4. + US3 → delete
5. Polish → docs, README, architecture and OpenAPI checks

## Notes

- Tests for shared files (`test_todo_service.py`, `test_todos_api.py`) are appended story by story; do not run T018/T023 in parallel with T013 edits to the same file.
- Commit after each task or logical group.
- Timestamps: store naive UTC, return Asia/Jakarta (`+07:00`) everywhere (FR-012).

---

## Phase 7: Convergence

**Purpose**: Remaining gaps found by `/speckit-converge` between the implementation and the spec, plan, and constitution.

- [X] T032 CRITICAL: Add field-level `examples` to every Pydantic field exposed in OpenAPI that lacks one (`TodoUpdate.description`, `ValidationErrorItem.loc/msg/type`, `ValidationErrorResponse.detail`) in src/pytodo/adapters/http/schemas.py, and extend tests/integration/test_openapi.py to assert every property of every component schema has both `description` and `examples` per Constitution III (partial)
- [X] T033 CRITICAL: Complete docstrings with Args, Returns, and Raises sections wherever applicable for all public functions and methods in src/pytodo/ (including `TodoService`, `Todo.update`, `TodoRepository` and its SQLAlchemy implementation, route handlers, `create_app`) per Constitution II (partial)
- [X] T034 [P] Add request-body examples for `POST /todos` and `PATCH /todos/{todo_id}` matching contracts/openapi.yaml (e.g. via `Body(openapi_examples=...)` in src/pytodo/adapters/http/routes.py) and assert them in tests/integration/test_openapi.py per contracts/openapi.yaml (partial)
