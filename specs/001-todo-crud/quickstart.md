# Quickstart: Personal Todo List Management

Validation guide proving the feature works end to end. Endpoints and payloads are defined in
[contracts/openapi.yaml](./contracts/openapi.yaml); field rules in [data-model.md](./data-model.md).

## Prerequisites

- Python 3.14 and `uv`
- From the repository root: `uv sync`

## Run the tests

```bash
uv run pytest tests/unit          # domain + use cases (mandatory, Constitution IV)
uv run pytest                     # all tests, including the HTTP + SQLite integration tests
```

Expected: all tests pass.

## Run the API

```bash
uv run pytodo                     # serves on http://127.0.0.1:8000
# optional: PYTODO_DATABASE_URL=sqlite:///./other.db uv run pytodo
```

Open http://127.0.0.1:8000/docs — all five `todos` operations appear with summaries, request
and response schemas, examples, and 404/422 responses (Constitution III).

## Manual scenarios

| # | Story | Action | Expected |
|---|-------|--------|----------|
| 1 | US1 | `curl -s localhost:8000/todos` on a fresh database | `200`, `[]` |
| 2 | US1 | `curl -s -X POST localhost:8000/todos -H 'content-type: application/json' -d '{"title":"  Buy milk  "}'` | `201`, `title` is `"Buy milk"`, `completed` is `false`, has `id`, `created_at` ends in `+07:00` |
| 3 | US1 | Create a second todo, then `GET /todos` | `200`, two items, newest first |
| 4 | US1 | `POST /todos` with `{"title":"   "}` | `422`, `detail[0].loc` ends in `"title"`; list unchanged |
| 5 | US2 | `PATCH /todos/1` with `{"completed":true}` | `200`, `completed` is `true`, `updated_at` later than before |
| 6 | US2 | `PATCH /todos/1` with `{"title":"Buy oat milk"}` | `200`, new title, `completed` still `true` |
| 7 | US2 | `PATCH /todos/999` with `{"completed":true}` | `404`, `{"detail": "Todo 999 not found"}` |
| 8 | US3 | `DELETE /todos/1` | `204`; `GET /todos/1` then returns `404` |
| 9 | US3 | `DELETE /todos/1` again | `404` |
| 10 | FR-010 | Stop the server, start it again, `GET /todos` | Remaining todos still present |
