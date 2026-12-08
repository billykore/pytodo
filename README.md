# PyTodo

A personal todo list: a REST API (FastAPI + SQLAlchemy + SQLite, hexagonal architecture)
and a React web app served by the same process. No login in this phase: all todos belong to a single user. Times are in
Asia/Jakarta (UTC+07:00).

## Run

```bash
uv sync
uv run pytodo            # http://127.0.0.1:8000
```

- API docs (Swagger UI): http://127.0.0.1:8000/docs, ReDoc: `/redoc`, spec: `/openapi.json`
- Database file: `./pytodo.db`; override with `PYTODO_DATABASE_URL=sqlite:///./other.db`

## Web app

Needs Node `^22.22.2 || ^24.15.0 || >=26` (jsdom 31 minimum).

```bash
cd frontend && npm install

# Production-like: build into the Python package, then one server serves UI + API
npm run build              # writes src/pytodo/adapters/web/static/ (git-ignored)
cd .. && uv run pytodo     # UI at http://127.0.0.1:8000/

# Development with hot reload (run the API too; /todos is proxied to :8000)
npm run dev                # http://localhost:5173
```

If the web app has not been built, `uv run pytodo` serves only the API (`/` returns 404).

### UI components and colors

The UI uses [shadcn/ui](https://ui.shadcn.com/) (Base UI primitives, plain JSX) on Tailwind CSS v4,
as the constitution requires (Principle V).

- Add a component with `npx shadcn@latest add <name>` (run in `frontend/`). It lands in
  `src/components/ui/`. Compose it in feature components; don't hand-roll buttons, inputs or
  checkboxes.
- Colors live only in the `:root` block of `frontend/src/index.css`. Use theme classes such as
  `bg-primary` and `text-muted-foreground`, never color literals or palette classes like
  `text-red-600`. `src/test/theme.test.js` enforces this, and `src/test/contrast.test.js`
  checks every theme pair against WCAG AA.
- Red (`destructive`) is only for the delete confirmation.
- Edits to generated `ui/` files must stay minimal and carry a `// pytodo:` comment. List
  them with `grep -rn 'pytodo:' frontend/src/components/ui`.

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
cd frontend && npm test -- --run   # web app (Vitest, fetch stubbed)
```

Both suites must pass before merging.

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
