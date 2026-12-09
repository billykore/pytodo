# Data Model: User Login

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All times are timezone-aware Asia/Jakarta (UTC+07:00) in the domain and naive UTC in the
database, as in feature 001.

## User (new domain entity, `domain/user.py`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | `int \| None` | Assigned on storage; `None` before. |
| `name` | `str` | Trimmed; 1–100 characters (FR-007). |
| `email` | `str` | Trimmed and lowercased; valid per FR-004 (one `@`, non-empty local part, domain contains a `.` not at either end, no whitespace); at most 254 characters. Unique (FR-005). |
| `password_hash` | `str` | Output of the `PasswordHasher` port; never the plain password (FR-009). |
| `created_at` | `datetime` | Set on creation; immutable. |

- **Built by**: `User.register(name, email, password_hash)`, which validates `name` and
  `email`. The password is validated by `validate_password` *before* hashing. Its rules:
  8–128 characters, not trimmed (FR-006).
- **Errors**: `UserValidationError(field, code, message)`.

| Field | Codes |
|-------|-------|
| `name` | `name_required`, `name_too_long` |
| `email` | `email_invalid`, `email_too_long` |
| `password` | `password_too_short`, `password_too_long` |

## Session (new domain entity, `domain/session.py`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | `int \| None` | Assigned on storage. |
| `user_id` | `int` | The owning user. |
| `token_hash` | `str` | Hex SHA-256 of the raw token; unique. The raw token exists only in the cookie. |
| `created_at` | `datetime` | Login or sign-up time. |
| `last_used_at` | `datetime` | Updated on every authenticated request. |

- `SESSION_IDLE_LIMIT = timedelta(days=7)`.
- `is_expired(at)` is `at - last_used_at >= SESSION_IDLE_LIMIT`.

**Lifecycle**:

```text
 login/sign-up ──▶ ACTIVE ──(request within 7 days: last_used_at = now)──▶ ACTIVE
                    │  │
                    │  └──(no request for 7 days)──▶ EXPIRED ──(next lookup)──▶ deleted
                    └──(logout on this device)──▶ deleted
```

- An expired session is deleted when it is next looked up.
- On every login, `SessionRepository.delete_expired(before)` also removes stale rows, so the
  table doesn't grow without limit.
- Other sessions of the same user are never touched by a logout (FR-011).

## Todo (existing entity, changed)

| Field | Change |
|-------|--------|
| `owner_id` | **New**, `int \| None`. The owning user's id. `None` only for rows that existed before this feature and haven't been claimed yet. |

- `Todo.create(owner_id, title, description=None)` now requires the owner.
- No other field or rule changes. `TodoResponse` doesn't expose `owner_id`.

## Ports (application layer, `application/ports.py`)

| Port | Operations |
|------|------------|
| `TodoRepository` (changed) | `add(todo)`, `get(owner_id, todo_id)`, `list(owner_id)`, `update(todo)`, `delete(owner_id, todo_id) -> bool`, **new** `claim_unowned(owner_id) -> int`. The reads and the delete only match the owner's rows. |
| `UserRepository` (new) | `add(user) -> User` (raises `EmailTakenError` on a duplicate email), `get(user_id) -> User \| None`, `get_by_email(email) -> User \| None` (email already normalized). |
| `SessionRepository` (new) | `add(session) -> Session`, `get_by_token_hash(token_hash) -> Session \| None`, `touch(session_id, at)`, `delete(session_id)`, `delete_expired(before) -> int`. |
| `PasswordHasher` (new) | `hash(password) -> str`, `verify(password, password_hash) -> bool`. |

## Application services

**`AccountService`** (new) handles sign-up:

`sign_up(name, email, password) -> User`

1. Validate the password.
2. Hash it.
3. Build the `User` with `User.register`.
4. Store it with `users.add`.
5. Call `todos.claim_unowned(user.id)` (FR-017).

**`AuthService`** (new) handles login, session checks and logout. It is given a clock and
the `PasswordHasher`.

| Operation | Behavior |
|-----------|----------|
| `log_in(email, password) -> (User, token)` | Looks the email up after normalizing it. For an unknown email it still verifies the password against a dummy hash, then raises `InvalidCredentialsError` (FR-008). On success it creates a session and deletes expired ones. |
| `start_session(user) -> token` | Used by sign-up so the new user is logged in (US2-1). |
| `authenticate(token) -> User` | Raises `NotAuthenticatedError` if the token is missing, unknown or expired. Otherwise it touches the session. |
| `log_out(token) -> None` | Deletes only that session. A missing or unknown token does nothing. |

**`TodoService`** (changed): every method takes `owner_id` first, and it is passed to the
repository.

**New errors** in `domain/errors.py`:

| Error | HTTP status |
|-------|-------------|
| `UserValidationError` | 422 |
| `EmailTakenError` | 409 |
| `InvalidCredentialsError` | 401 |
| `NotAuthenticatedError` | 401 |

## Storage (`adapters/persistence/`)

```text
users
  id             INTEGER PRIMARY KEY AUTOINCREMENT
  name           VARCHAR(100) NOT NULL
  email          VARCHAR(254) NOT NULL UNIQUE      -- stored lowercased
  password_hash  VARCHAR(255) NOT NULL
  created_at     DATETIME     NOT NULL             -- naive UTC

sessions
  id             INTEGER PRIMARY KEY AUTOINCREMENT
  user_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE
  token_hash     CHAR(64) NOT NULL UNIQUE
  created_at     DATETIME NOT NULL
  last_used_at   DATETIME NOT NULL
  INDEX ix_sessions_user_id (user_id)

todos  (existing; one column added by upgrade_schema)
  owner_id       INTEGER NULL REFERENCES users(id)
  INDEX ix_todos_owner_id (owner_id)
```

`upgrade_schema(engine)` is idempotent. It adds `todos.owner_id` and its index only when
the column is missing (research §6).
