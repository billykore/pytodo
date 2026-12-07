# PyTodo

A personal todo list REST API (FastAPI + SQLAlchemy + SQLite), built with hexagonal
architecture. No login in this phase: all todos belong to a single user. Times are in
Asia/Jakarta (UTC+07:00).

## Run

```bash
uv sync
uv run pytodo            # http://127.0.0.1:8000
```

- API docs (Swagger UI): http://127.0.0.1:8000/docs, ReDoc: `/redoc`, spec: `/openapi.json`
- Database file: `./pytodo.db`; override with `PYTODO_DATABASE_URL=sqlite:///./other.db`

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/todos` | List todos, newest first |
| POST | `/todos` | Create a todo |
| GET | `/todos/{id}` | Get one todo |
| PATCH | `/todos/{id}` | Update title, description and/or completed |
| DELETE | `/todos/{id}` | Delete a todo |

## Test

```bash
uv run pytest tests/unit   # domain + use cases
uv run pytest              # everything, including HTTP + SQLite tests
```

## Lint

```bash
uv run ruff check .          # lint (includes docstring rules for src/)
uv run ruff format .         # format
```

## Layout

```text
src/pytodo/
├── domain/        # Todo entity and rules (no frameworks)
├── application/   # use cases (TodoService) and ports (TodoRepository)
├── adapters/      # http (router, handlers, schemas) and persistence (SQLAlchemy)
└── app.py         # composition root
```

See `.specify/memory/constitution.md` for the project rules and `specs/001-todo-crud/` for the
spec, plan, and contract.
