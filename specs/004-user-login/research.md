# Research: User Login

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-08

The Technical Context left no open NEEDS CLARIFICATION items. The spec already settles the
product choices (see its Clarifications). This file records the technical decisions behind
the plan, each with its rationale and the alternatives rejected.

Measured on the development machine (Python 3.14.9, FastAPI 0.165.2, SQLAlchemy 2.1.10,
Pydantic 2.14.4): one `hashlib.scrypt` hash at n=2¹⁷, r=8, p=1 takes **0.29 s**.

---

## 1. Password hashing

**Decision**: Use the standard library's `hashlib.scrypt` with n=2¹⁷, r=8, p=1, a 16-byte
random salt and a 64-byte key. That is OWASP's minimum scrypt setting, using 128 MiB per
hash. Store the hash as one self-describing string:
`scrypt$n=131072,r=8,p=1$<salt b64>$<key b64>`. Verify with `hmac.compare_digest`. The
hasher sits behind a `PasswordHasher` port. Its adapter takes the cost settings as
arguments, so tests use a cheap cost and unit tests use a fake.

**Rationale**:
- scrypt is memory-hard and on OWASP's recommended list.
- It needs no new runtime dependency (Technology Constraints).
- At 0.29 s per hash, login and sign-up stay well inside SC-006's 2 s.
- The parameters live inside each stored hash, so the cost can be raised later without
  breaking existing accounts.

**Alternatives considered**:
- Argon2id through `argon2-cffi` or `pwdlib`: OWASP's first choice, but it adds a compiled
  dependency for no gain the threat model here needs.
- bcrypt: also a new dependency, and it silently truncates passwords at 72 bytes. That clashes
  with FR-006's 128-character limit.
- PBKDF2 (`hashlib.pbkdf2_hmac`): standard library too, but not memory-hard. It needs 600,000
  iterations to match.

## 2. Sessions: server-side, opaque token in a cookie

**Decision**:
- **Token**: on login or sign-up, the server makes a random token
  (`secrets.token_urlsafe(32)`, 256 bits).
- **Storage**: it stores only the token's SHA-256 digest in a `sessions` row, alongside the
  user id, creation time and last-used time.
- **Cookie**: the raw token goes to the browser in a `pytodo_session` cookie set with
  `HttpOnly; SameSite=Lax; Path=/; Max-Age=604800`. `Secure` is added when the request
  arrived over HTTPS.
- **Use**: every authenticated request looks the digest up and rejects the session if it
  went unused for 7 days or more. Otherwise it sets `last_used_at` to now and sends the
  cookie again with a fresh `Max-Age` (FR-010).
- **Logout**: deletes that one row (FR-011).

**Rationale**:
- Logout must end one device's session while the others continue. Expiry slides with use.
  Both need server-side state. A stateless token such as a JWT can neither be revoked
  individually nor slide its expiry without that state.
- Hashing the token means a leaked database file contains no usable sessions.
- `HttpOnly` keeps the token away from page scripts.

**Alternatives considered**:
- JWT in a cookie or `Authorization` header: logging out one device would need a denylist,
  which is a server-side table anyway. Rejected.
- Token in `localStorage` with a bearer header: any XSS could read it. Rejected.
- Starlette `SessionMiddleware` (signed cookie): the session lives in the cookie, so logout
  cannot invalidate it on the server. It also needs `itsdangerous`. Rejected.
- Writing `last_used_at` only once per N minutes: this saves writes, but a personal app's
  traffic makes the saving negligible. It is not worth the extra rule.

## 3. Cross-site request forgery

**Decision**:
- **Cookie**: `SameSite=Lax` keeps browsers from sending the cookie on cross-site `POST`,
  `PATCH` and `DELETE` requests.
- **Request shape**: every write endpoint that takes a body requires
  `Content-Type: application/json`, so plain HTML forms from other sites can't call it.
- **Reads**: `GET` endpoints have no side effects.

**Rationale**: The web app and API share one origin (they are served by the same process,
and the Vite proxy covers development). Lax plus JSON-only bodies covers the remaining risk
without a token scheme.

**Alternatives considered**:
- Double-submit CSRF token: more moving parts with no added protection for a same-origin
  app. Rejected.
- `SameSite=Strict`: a link to PyTodo from another site, such as a chat message, would open
  logged out. Rejected.

## 4. Authenticating todo requests (FastAPI side)

**Decision**: A FastAPI dependency in the HTTP adapter reads the cookie and returns the
current user, using `fastapi.security.APIKeyCookie(name="pytodo_session", auto_error=False)`.
It calls `AuthService.authenticate(token)` and refreshes the cookie on the response. The
`/todos` router declares the dependency once (`dependencies=` on the router, plus a
`current_user` parameter on each handler). A missing, unknown or expired session raises
`NotAuthenticatedError`, mapped to **401** `{"detail": "Not authenticated"}`.

**Rationale**:
- `APIKeyCookie` makes `/docs` show the cookie security scheme on every protected
  operation (Principle III).
- The domain and application layers stay free of FastAPI (Principle I).
- 401 lets the web app tell "log in again" apart from other failures.

**Note**: FastAPI applies cookies set on a dependency's `Response` only when the handler
does not return a `Response` itself. `delete_todo` therefore changes to `return None` with
`status_code=204`, so its cookie refresh is not lost.

## 5. Todo ownership

**Decision**:
- **Data**: `Todo` gains `owner_id: int | None`, and the `todos` table gains a nullable
  `owner_id` column referencing `users.id`, with an index.
- **Queries**: every `TodoService` operation takes the caller's `owner_id`. The repository
  filters by it on list, get, update and delete, so another user's todo is simply "not
  found": 404 `Todo <id> not found` (FR-012, FR-013).
- **API**: `TodoResponse` does not expose `owner_id`, so the todo response shape doesn't
  change.

**Rationale**:
- Filtering in the query, not after it, means no code path can return someone else's todo.
- Answering "not found" (not "forbidden") doesn't reveal that the id exists.

**Alternatives considered**:
- Load the todo and then compare owners in the service: it works, but every new query must
  remember the check. Rejected.
- 403 for another user's todo: it leaks that the id exists, and it contradicts FR-013.

## 6. Upgrading an existing database

**Decision**: Add an idempotent `upgrade_schema(engine)` step to the persistence adapter. It
runs at startup after `create_all`:
1. `create_all` creates the new `users` and `sessions` tables.
2. If `todos` has no `owner_id` column, run
   `ALTER TABLE todos ADD COLUMN owner_id INTEGER REFERENCES users(id)` and
   `CREATE INDEX ix_todos_owner_id ON todos(owner_id)`.

Existing todos keep `owner_id = NULL`. They belong to no one and are invisible until claimed
(§7).

**Rationale**:
- `create_all` never alters existing tables. The project has no migration tool, and this
  is the only schema change so far.
- SQLite supports `ADD COLUMN` with a nullable foreign key directly.

**Alternatives considered**: Alembic. It's the right tool once there are several migrations,
but it's a new dependency plus a migrations folder for a single column. Revisit at the next
schema change.

## 7. Giving existing todos to the first account (FR-017)

**Decision**: `AccountService.sign_up` stores the new user, then calls
`TodoRepository.claim_unowned(owner_id)`. That runs
`UPDATE todos SET owner_id = :id WHERE owner_id IS NULL` and returns the number of rows
changed. It runs on every sign-up. After the first one there are no unowned todos left,
because every new todo is created with an owner, so later sign-ups claim nothing.

**Rationale**:
- One atomic `UPDATE` settles the race when two first sign-ups happen at once: whichever
  commits first takes all the rows, and the other updates zero.
- No "is this the first user?" check is needed.

**Trade-off**: The user insert and the claim are two transactions. If the process dies
between them, the old todos stay unowned until the next sign-up claims them. Nothing is lost,
and for a personal app this is acceptable. A shared unit-of-work port would close the gap,
but it would change every repository. Rejected for now.

## 8. Email, name and password rules

**Decision**: The domain owns the rules (framework-free), in `domain/user.py`:
- **Email**: trim, then require exactly one `@`, a non-empty local part, and a domain that
  contains a `.` and doesn't start or end with one. No whitespace anywhere, at most 254
  characters. Store it lowercased; uniqueness is compared on the lowercased form (FR-004,
  FR-005).
- **Name**: trim, 1–100 characters (FR-007).
- **Password**: 8–128 characters, counted as typed: not trimmed, Unicode code points
  (FR-006).

The Pydantic request models declare the same length limits and examples for the OpenAPI docs.
The domain checks everything again and raises `UserValidationError(field, code, message)`.

FastAPI's default 422 copies each rejected value into the response, so the app replaces that
handler with one that returns only `loc`, `msg` and `type` (FR-009).

On the database side, the `users.email` column has a `UNIQUE` constraint. A sign-up that hits
it raises `EmailTakenError`. That is how two simultaneous sign-ups with the same email end
with exactly one winner.

**Alternatives considered**:
- Pydantic `EmailStr`: `email-validator` happens to be installed through `fastapi[standard]`,
  but it applies different, stricter rules than FR-004 (deliverability, IDNA). It would also
  put the rule in the adapter instead of the domain. Rejected.
- Case-preserving storage plus a case-insensitive unique index (`lower(email)`): more SQL for
  no user-visible gain. Showing the address lowercased is fine.

## 9. Not revealing whether an email is registered at login (FR-008)

**Decision**:
- **Same answer**: an unknown email and a wrong password both return 401 with
  `{"detail": "Email or password is incorrect"}`.
- **Same timing**: for an unknown email the service still verifies the password against a
  fixed dummy hash, so both paths take about one scrypt verification.

**Note**: Sign-up must say "An account with this email already exists" (US2-2), and that does
reveal registration. The spec chose this explicitly, and it costs an attacker a sign-up
attempt per guess. Accepted.

## 10. Response caching

**Decision**: Every `/auth/*` and `/todos*` response carries `Cache-Control: no-store`, set
by a small middleware in the composition root that applies to those path prefixes.

**Rationale**: After logout, a back-button visit or another person on the same browser must
not see cached todo data (US3-2).

## 11. Web app: auth state without a router

**Decision**:
- **Auth state**: `App` gains one state, `auth`:
  `{status: 'checking' | 'anonymous' | 'signed-in', user}`.
- **First load**: on load, `GET /auth/me` decides between the auth screen and the todo
  screen. A 401 on any later todo request switches back to the auth screen, with the notice
  "Please log in again."
- **Components**:
  - A new `AuthScreen` holds `LoginForm` and `SignUpForm`, switched by a link-style Button.
  - A new `AccountBar` shows the user's name and a "Log out" Button (FR-014).
- **Building blocks**: all of these are made from the shadcn Card, Label, Input, Button and
  Alert components already in `components/ui/` (Principle V), so nothing new is generated.
- **Client checks**: these mirror §8 in `validation.js`, for instant inline messages. The
  server stays the authority.

**Rationale**: Only two screens exist and the URL never needs to name them, so a router
library would be an unjustified dependency. The back button after logout lands on the same
single page, which shows the auth screen because the session is gone.

**Alternatives considered**:
- `react-router`: a new dependency, and it adds route guards for what is effectively a
  two-state switch. Rejected.
- Separate server-rendered login page: it splits the UI across two technologies. Rejected.

**Dev server**: the Vite proxy must forward `/auth` as well as `/todos` to :8000, so cookies
stay same-origin in development.

## 12. Tests

**Decision**:
- **Unit tests** (`tests/unit/`): the `User` rules, `AccountService` (sign-up, claim,
  duplicate email) and `AuthService` (login, wrong password, unknown email, authenticate,
  sliding expiry with an injected clock, logout of one session only). They use in-memory
  fakes for the `UserRepository` and `SessionRepository` ports and a `FakePasswordHasher`.
  `TodoService` tests gain owner scoping.
- **Integration tests** (`tests/integration/`): the auth endpoints, the 401 on `/todos`
  without a cookie, cross-user 404s, and the upgrade of a database file that has the old
  schema with existing todos. The adapter's real `ScryptPasswordHasher` gets one round-trip
  test at production cost. Every other integration test injects a low-cost hasher through
  `create_app(..., password_hasher=...)`.
- **Frontend tests** (`frontend/src/test/`): Vitest for `AuthScreen` validation and
  messages, the `App` auth switch, and the 401 handling in `api.js`.
