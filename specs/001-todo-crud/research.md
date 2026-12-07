# Research: Personal Todo List Management

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-06

## 1. ORM

- **Decision**: SQLAlchemy 2.0 (typed declarative mapping, synchronous `Session`).
- **Rationale**: The most mature Python ORM with first-class SQLite support and full typing in
  2.0. Its ORM models live entirely in the outbound adapter, so the domain stays free of
  persistence code (Constitution I).
- **Alternatives considered**:
  - *SQLModel*: built to merge Pydantic API schemas with ORM tables. That merge is exactly what
    hexagonal architecture forbids (domain/API/persistence in one class), so its main benefit is
    lost; it also wraps SQLAlchemy, adding a layer without adding capability.
  - *Tortoise ORM / Peewee*: smaller ecosystems, weaker typing; no advantage here.

## 2. Sync vs async database access

- **Decision**: Synchronous SQLAlchemy with plain `def` route handlers.
- **Rationale**: SQLite is a local file; async gives no throughput benefit for a single-user app.
  FastAPI runs `def` handlers in a threadpool, so the event loop is not blocked. Avoids an extra
  async driver dependency (`aiosqlite`).
- **Alternatives considered**: `AsyncSession` + `aiosqlite` — more moving parts, no gain at this
  scale (spec: ≤ ~1,000 todos, one user).

## 3. Schema creation / migrations

- **Decision**: Create tables with `Base.metadata.create_all()` at startup.
- **Rationale**: One table, no existing data to migrate. Meets FR-010 (data persists across
  restarts) with zero extra tooling.
- **Alternatives considered**: Alembic — the right tool once the schema changes after release;
  adopt it at the first schema change (e.g., when multi-user support adds an owner column).

## 4. SQLite with FastAPI threads

- **Decision**: Engine created with `connect_args={"check_same_thread": False}`; the repository
  receives a session factory and opens one short-lived `Session` per operation.
- **Rationale**: FastAPI's threadpool may use a connection from another thread. Sessions owned by
  the repository let repository, service and handler be built once at startup by plain
  constructor injection. If one request ever needs several writes in a single transaction,
  introduce a unit of work.

## 5. Where validation lives

- **Decision**: The domain `Todo` enforces title/description rules (source of truth, unit-tested).
  The HTTP request schemas mirror the same limits via Pydantic constraints.
- **Rationale**: Constitution I puts business rules in the domain; Constitution III requires the
  OpenAPI spec to show field constraints (`minLength`, `maxLength`). Pydantic rejects bad input
  early with a field-named 422 (FR-008); the domain check guarantees the rule holds for any
  future adapter (e.g., a CLI).

## 6. Error responses

- **Decision**: Domain raises `TodoNotFoundError` / `TodoValidationError`; the HTTP adapter maps
  them to `404` and `422`. Every error body has a `detail` key. Not-found uses a string; validation errors (from Pydantic
  or from the domain) use FastAPI's list shape `[{loc, msg, type}]`, so both validation sources
  look the same to clients.
- **Rationale**: Keeps HTTP concerns out of the domain; one error shape is simpler for clients.

## 7. Identifiers and timestamps

- **Decision**: Integer auto-increment IDs. Timestamps are stored in UTC and returned in
  Asia/Jakarta time (ISO 8601 with `+07:00`, per spec FR-012). SQLite does not store time zones,
  so the adapter writes naive UTC and, on read, attaches UTC and converts with
  `zoneinfo.ZoneInfo("Asia/Jakarta")`. The domain gets "now" from a single helper returning
  Jakarta-aware time.
- **Why store UTC, show Jakarta**: storage stays unambiguous if the display zone ever becomes
  configurable; Jakarta has no daylight saving, so conversion is lossless. `zoneinfo` is
  stdlib and uses the OS time zone database (present on macOS/Linux; Windows would need the
  `tzdata` package).
- **Rationale**: Single user, single database — integers are the simplest unique ID. UUIDs can
  be introduced with multi-user/sync support if needed.
- **Alternatives considered**: UUIDv4 — no current need, longer URLs.

## 8. Partial updates

- **Decision**: `PATCH /todos/{id}` accepts any subset of `title`, `description`, `completed`.
  Only fields present in the request body are changed (`model_fields_set`); sending
  `"description": null` clears the description.
- **Rationale**: Matches FR-005 ("individually or together"); an empty body is a no-op, as the
  spec's edge cases require.

## 9. Configuration

- **Decision**: One environment variable, `PYTODO_DATABASE_URL`, default `sqlite:///./pytodo.db`.
- **Rationale**: Only one setting exists; reading `os.environ` avoids a settings library. Tests
  point it at a temporary file or in-memory database.

## 10. Testing approach

- **Decision**: `pytest`. Unit tests (mandatory, Constitution IV) cover the domain and the
  application service using an in-memory fake repository. One integration test module drives the
  HTTP API through FastAPI's `TestClient` (bundled `httpx`) against a temporary SQLite file,
  covering the SQLAlchemy adapter and error mapping end to end.

## New dependency

- `sqlalchemy>=2.0` — runtime. Justified above (Technology Constraints require justification).
  Everything else (`fastapi`, `pydantic`, `uvicorn`, `httpx`, `pytest`) is already locked.
