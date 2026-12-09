# PyTodo

A todo list with accounts: a REST API (FastAPI + SQLAlchemy + SQLite, hexagonal architecture)
and a React web app served by the same process. Each user signs up with a name, email and
password and sees only their own todos. Times are in Asia/Jakarta (UTC+07:00).

## Accounts

- Anyone who can open the app can **sign up** (name, email, password of 8–128 characters).
  Emails are unique, compared case-insensitively.
- **Log in** with email and password. A login lasts until it goes unused for 7 days; every
  use resets the 7 days. Logging out ends only that device's session.
- Sessions are an HttpOnly `pytodo_session` cookie. Passwords are stored only as scrypt hashes.
- Repeated failed logins are not limited in this phase.

### Upgrading from a version without accounts

Back up first: `cp pytodo.db pytodo.db.bak`. On start, the app adds an owner column to the
existing `todos` table. Existing todos are kept but hidden until the **first account is
created**; that account receives all of them. Later accounts start with an empty list.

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

# Development with hot reload (run the API too; /todos and /auth are proxied to :8000)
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
| POST | `/auth/signup` | Create an account and log it in |
| POST | `/auth/login` | Log in (sets the session cookie) |
| POST | `/auth/logout` | Log out this device |
| GET | `/auth/me` | The logged-in user |
| GET | `/todos` | List your todos, newest first |
| POST | `/todos` | Create a todo |
| GET | `/todos/{id}` | Get one of your todos |
| PATCH | `/todos/{id}` | Update title, description and/or completed |
| DELETE | `/todos/{id}` | Delete one of your todos |

Every `/todos` operation needs a session (401 otherwise). Another user's todo answers 404.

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
├── domain/        # Todo, User and Session entities and rules (no frameworks)
├── application/   # use cases (TodoService, AccountService, AuthService) and ports
├── adapters/      # http (routers, handlers, schemas, session cookie), persistence
│                  # (SQLAlchemy, schema upgrade) and security (scrypt hasher)
└── app.py         # composition root
```

See `.specify/memory/constitution.md` for the project rules, and `specs/` for each feature's
spec, plan and contracts (`specs/004-user-login/` for accounts).
