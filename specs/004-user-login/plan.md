# Implementation Plan: User Login

**Branch**: `004-user-login` | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/004-user-login/spec.md`

## Summary

PyTodo gets accounts. People sign up with a name, email and password, log in with email and
password, and log out one device at a time. Each user sees only their own todos.

**Backend**: the work follows the existing hexagonal layout:
- **Domain**: new `User` and `Session` entities with the email, name and password rules.
- **Application**: an `AccountService` and an `AuthService` behind new `UserRepository`,
  `SessionRepository` and `PasswordHasher` ports. `TodoService` becomes owner-scoped.
- **Adapters**:
  - SQLAlchemy repositories with `users` and `sessions` tables, plus an idempotent startup
    step that adds `todos.owner_id`.
  - A standard-library scrypt hasher.
  - FastAPI `/auth` routes, plus a cookie dependency that protects `/todos`.

**Sessions**: server-side, opaque tokens. Each token is stored as a SHA-256 hash and carried
in an HttpOnly `SameSite=Lax` cookie. Expiry slides to 7 days after last use.

**Existing todos**: they go to the first account through one atomic `UPDATE`.

**Web app**: it gains a shadcn-built auth screen (Log in and Create an account) and an
account bar with Log out, switched by auth state without a router.

See [research.md](./research.md) for each decision and the alternatives rejected.

## Technical Context

**Language/Version**: Python 3.14 (backend); JavaScript ES2023 with JSX (frontend). Both
unchanged.

**Primary Dependencies**:
- Backend: FastAPI 0.165, SQLAlchemy 2.1 and Pydantic 2.14 (all existing). Hashing and
  tokens use the standard library (`hashlib.scrypt`, `secrets`, `hmac`).
- Frontend: React 19.3, Vite 8, Tailwind 4.3 and shadcn/ui components already generated
  (Card, Label, Input, Button, Alert).
- **No new runtime dependencies.**

**Storage**: SQLite through SQLAlchemy (existing `pytodo.db`):
- New `users` and `sessions` tables.
- A new nullable `todos.owner_id`, added in place by `upgrade_schema`; there is no migration
  tool (research §6).

**Testing**: pytest for unit tests (in-memory fakes for every port) and integration tests
(TestClient with a temporary SQLite file and a low-cost hasher). Vitest with Testing Library
for the frontend.

**Target Platform**: Local web server (`uv run pytodo`, 127.0.0.1:8000). Current Chrome,
Firefox, Safari and Edge, at 320 px and wider.

**Project Type**: Web application: a Python API serving a built React SPA from the same
origin.

**Performance Goals**:
- Login and sign-up respond within 2 s (SC-006). A scrypt hash takes 0.29 s.
- Session checks cost one indexed lookup plus one update per request.

**Constraints**:
- Passwords are never stored, logged or returned (FR-009, SC-005).
- Login gives the same answer and similar timing for an unknown email and a wrong password
  (FR-008).
- Another user's todo is answered as 404, never 403 (FR-013).
- Existing todos are kept (FR-017).
- The todo API's request and response bodies don't change. Only 401 and owner scoping are
  added.

**Scale/Scope**:
- A personal or small-group app: tens of users and up to about 1,000 todos each.
- 4 new endpoints; 5 endpoints gain auth.
- 2 new frontend components (`AuthScreen`, `AccountBar`); `App.jsx` and `api.js` change.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|-----------|------|--------------|-------------|
| I. Hexagonal Architecture | Domain and application import no framework; ports are defined in the application layer; one composition root | ✅ Planned as a domain/ports/adapters split | ✅ `User`, `Session` and the rules are in `domain/`. The services and the 3 new ports are in `application/`. Hashing (`adapters/security/`), SQL (`adapters/persistence/`) and the cookie and HTTP code (`adapters/http/`) are adapters. All wiring happens in `app.py`. The application layer uses only the standard library (`secrets`, `hashlib`, `datetime`). The existing `test_architecture.py` guards this |
| II. Fully Documented Code | Docstrings and type hints on all public code; ports document their contracts | ✅ | ✅ Each port's operations and errors are specified in data-model.md. Ruff's `D` rules enforce docstrings |
| III. API Specification | Every endpoint has summary, description, tags, models and documented errors | ✅ | ✅ [contracts/openapi.yaml](./contracts/openapi.yaml). The 4 `/auth` operations have Pydantic models with examples. The `sessionCookie` scheme is set through `APIKeyCookie`, so `/docs` shows it. 401, 404 and 409 are documented. The todo operations' metadata gains 401 in the same change |
| IV. Unit Testing | Every new entity and use case is unit-tested, with no real infrastructure, covering success and every error | ✅ | ✅ Research §12: `User` rules, `AccountService` and `AuthService` (with a clock, the fake hasher and fake repositories), and the owner-scoped `TodoService`. The scrypt adapter is tested at integration level only |
| V. UI Design System | shadcn components only, theme variables only, AA contrast, accessibility kept | ✅ | ✅ The auth screen and account bar compose the existing `ui/` Card, Label, Input, Button and Alert. No new generated components, no hard-coded colors (guarded by the existing `theme.test.js`). Labels, focus and `aria-invalid` are specified in [contracts/ui-contract.md](./contracts/ui-contract.md) |
| Tech constraints | New runtime dependencies justified | ✅ None | ✅ None: scrypt instead of argon2 or bcrypt, and no router (research §1, §11) |

**Result**: PASS before and after design. No Complexity Tracking entries.

## Project Structure

### Documentation (this feature)

```text
specs/004-user-login/
├── plan.md              # This file
├── research.md          # Phase 0: decisions (hashing, sessions, CSRF, upgrade, UI state)
├── data-model.md        # Phase 1: User, Session, Todo.owner_id, ports, tables
├── quickstart.md        # Phase 1: automated checks, DB upgrade, curl and browser walkthroughs
├── contracts/
│   ├── openapi.yaml     # Phase 1: /auth operations in full + /todos auth changes
│   └── ui-contract.md   # Phase 1: auth screen, account bar, messages, screen switching
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
src/pytodo/
├── app.py                          # CHANGED: wire the new services and adapters, map the new errors
│                                   #   (401/409/422), no-store middleware, upgrade_schema at startup,
│                                   #   optional password_hasher argument for tests, API description
├── domain/
│   ├── errors.py                   # CHANGED: UserValidationError, EmailTakenError,
│   │                               #   InvalidCredentialsError, NotAuthenticatedError
│   ├── todo.py                     # CHANGED: owner_id field; Todo.create(owner_id, …)
│   ├── user.py                     # NEW: User entity, normalize/validate email, name, password
│   └── session.py                  # NEW: Session entity, SESSION_IDLE_LIMIT, is_expired
├── application/
│   ├── ports.py                    # CHANGED: owner-scoped TodoRepository + claim_unowned;
│   │                               #   NEW UserRepository, SessionRepository, PasswordHasher
│   ├── todo_service.py             # CHANGED: every operation takes owner_id
│   ├── account_service.py          # NEW: sign_up (+ claim of existing todos)
│   └── auth_service.py             # NEW: log_in, start_session, authenticate, log_out
├── adapters/
│   ├── persistence/
│   │   ├── todo_repository.py        # RENAMED from sqlalchemy_repository.py; CHANGED: TodoRecord.owner_id,
│   │   │                             #   owner filters, claim_unowned
│   │   ├── user_repository.py        # NEW: UserRecord + SqlAlchemyUserRepository
│   │   ├── session_repository.py     # NEW: SessionRecord + SqlAlchemySessionRepository
│   │   └── schema.py                 # NEW: upgrade_schema(engine)
│   ├── security/
│   │   ├── __init__.py               # NEW
│   │   └── scrypt_hasher.py          # NEW: ScryptPasswordHasher (implements PasswordHasher)
│   └── http/
│       ├── auth.py                   # NEW: APIKeyCookie scheme, current_user dependency,
│       │                             #   set/clear cookie helpers
│       ├── auth_handlers.py          # NEW: AuthHandler (sign_up, log_in, log_out, me)
│       ├── auth_routes.py            # NEW: /auth router + OpenAPI metadata
│       ├── todo_handlers.py          # RENAMED from handlers.py; CHANGED: handlers take current_user;
│       │                             #   delete returns None
│       ├── todo_routes.py            # RENAMED from routes.py; CHANGED: router-level auth dependency,
│       │                             #   401 responses
│       └── schemas.py                # CHANGED: SignUpRequest, LoginRequest, UserResponse

tests/
├── unit/
│   ├── fakes.py                    # CHANGED: owner-aware todo fake; NEW user/session fakes,
│   │                               #   FakePasswordHasher, FakeClock
│   ├── test_user.py                # NEW
│   ├── test_session.py             # NEW
│   ├── test_account_service.py     # NEW
│   ├── test_auth_service.py        # NEW
│   ├── test_todo.py                # CHANGED: owner_id
│   ├── test_todo_service.py        # CHANGED: owner scoping
│   └── test_architecture.py        # unchanged (already scans all domain/application files)
└── integration/
    ├── conftest.py                 # NEW: app with a low-cost hasher, signed-in client fixtures
    ├── test_auth_api.py            # NEW: sign-up, login, logout, me, cookie flags, no-store
    ├── test_todos_api.py           # CHANGED: runs signed in; 401 without a session; cross-user 404s
    ├── test_schema_upgrade.py      # NEW: old-schema DB → owner_id added → first sign-up claims
    ├── test_scrypt_hasher.py       # NEW: real-cost round trip, hash format, wrong password
    ├── test_openapi.py             # CHANGED: auth tag, security scheme, 401 on todo operations
    └── test_web_app.py             # unchanged

frontend/
├── vite.config.js                  # CHANGED: proxy '/auth' as well as '/todos'
└── src/
    ├── api.js                      # CHANGED: 401 → ApiError(401, "Please log in again.");
    │                               #   signUp, logIn, logOut, getCurrentUser; auth error messages
    ├── validation.js               # CHANGED: emailError, nameError, passwordError
    ├── App.jsx                     # CHANGED: auth state (checking/anonymous/signed-in), 401 handling
    ├── components/
    │   ├── AuthScreen.jsx          # NEW: Log in + Create an account forms (Card/Label/Input/Button/Alert)
    │   └── AccountBar.jsx          # NEW: "Signed in as …" + Log out
    └── test/
        ├── AuthScreen.test.jsx     # NEW
        ├── App.test.jsx            # CHANGED: mocks /auth/me; auth switching; 401 → login
        └── api.test.js             # CHANGED: 401 mapping, auth calls

README.md                           # CHANGED: accounts, first sign-up claims existing todos, backup advice
```

**Structure Decision**: Keep the existing single-project Python package plus `frontend/`.
New code goes into the existing `domain/`, `application/` and `adapters/` packages. The only
new package is `adapters/security/`, for the hasher adapter.

## Complexity Tracking

No violations to justify.
