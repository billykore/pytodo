# Tasks: User Login

**Input**: Design documents from `specs/004-user-login/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/openapi.yaml, contracts/ui-contract.md, quickstart.md

**Tests**:
- **Unit tests** are mandatory for every new entity and use case (Constitution IV).
- **Integration and frontend tests** are included because plan.md and quickstart.md §1 list
  them as the acceptance checks.
- **Order**: within each story, write the tests first and confirm they fail before
  implementing.

**Conventions**:
- **Commands**:
  - Python: run from the repo root (`uv run pytest`, `uv run ruff check .`).
  - Frontend: run in `frontend/` (`npm test -- --run`, `npm run lint`).
- **Documentation**: every new public module, class, function and method needs a Google-style
  docstring and type hints (Constitution II; ruff `D` rules enforce it).
- **Times**: Asia/Jakarta in the domain, naive UTC in the database, as in `pytodo/domain/todo.py`.
- **UI**: new UI uses only the existing `frontend/src/components/ui/` components and theme
  variables, with no hard-coded colors (Constitution V).

**Story order and why**:
- US1 (log in) protects `/todos` but doesn't scope them by owner yet. The tests create accounts
  directly through the repository.
- US2 (sign-up), US3 (log out) and US4 (own todos and the upgrade of existing todos) each build
  on that.
- See "Dependencies" before shipping: **do not release to more than one person before US4 is
  done.**

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task).
- **[Story]**: the user story the task belongs to (US1–US4).

---

## Phase 1: Setup

- [X] T001 Record the baseline. Run `uv run pytest`, `uv run ruff check .`, and in frontend/ `npm test -- --run` and `npm run lint`. Add a `## Results` section at the end of specs/004-user-login/quickstart.md holding the date and the passing test counts.
- [X] T002 Back up the local database with `cp pytodo.db pytodo.db.bak`. It is git-ignored, so the copy is the only backup. Don't start the server on the new code before this step.
- [X] T003 [P] In frontend/vite.config.js, change `server.proxy` to `{ '/todos': 'http://127.0.0.1:8000', '/auth': 'http://127.0.0.1:8000' }` (research §11). Leave everything else unchanged.
- [X] T004 [P] Create the package src/pytodo/adapters/security/__init__.py, containing just the module docstring `"""Security adapters (password hashing)."""`.

---

## Phase 2: Foundational (blocks all user stories)

**Purpose**: the User and Session domain, the new ports, the hashing and storage adapters, the
session-checking part of `AuthService`, the cookie dependency, and the error mapping. Every
story needs these.

### Tests first

- [X] T005 [P] Write tests/unit/test_user.py. It covers:
  - `normalize_email`: it trims and lowercases.
  - `validate_email` accepts `ana@example.com` and `a.b@sub.example.co`.
  - `validate_email` raises `UserValidationError` with field `email` and code `email_invalid` for: `""`, `ana@`, `@example.com`, `ana.example.com`, `ana@@example.com`, `ana@example`, `ana@.example.com`, `ana@example.com.` and `an a@example.com`.
  - `validate_email` raises code `email_too_long` for a 255-character address.
  - `validate_name`: it trims; `"   "` gives `name_required`; 101 characters give `name_too_long`; 100 characters are accepted.
  - `validate_password`: 7 characters give `password_too_short`; 8 spaces are accepted and not trimmed; 129 characters give `password_too_long`; 128 are accepted; length is counted in code points (e.g. 8 emoji are accepted).
  - `User.register(name, email, password_hash)` returns a user with `id=None`, the trimmed name, the normalized email, the given hash and an aware `created_at`, and raises on an invalid name or email.
- [X] T006 [P] Write tests/unit/test_session.py. It covers:
  - `SESSION_IDLE_LIMIT == timedelta(days=7)`.
  - `Session.is_expired(at)` is False at `last_used_at + 7 days - 1 s` and True at exactly `+ 7 days` and later.
- [X] T007 [P] Write tests/integration/test_scrypt_hasher.py using `ScryptPasswordHasher()` at the production cost. It covers:
  - `hash("correct horse")` starts with `scrypt$n=131072,r=8,p=1$` and does not contain the password.
  - Two hashes of the same password differ (random salt).
  - `verify` returns True for the right password and False for a wrong one.
  - `verify` returns False for a malformed stored string such as `"garbage"`, without raising.
  - `ScryptPasswordHasher(n=2**4)` round-trips too.

### Domain

- [X] T008 Extend src/pytodo/domain/errors.py with these errors, each with a docstring:
  - `UserError(Exception)`, the base class.
  - `UserValidationError(UserError)`, with `__init__(field: str, code: str, message: str)` that stores all three.
  - `EmailTakenError(UserError)`, with message "An account with this email already exists".
  - `InvalidCredentialsError(UserError)`, with message "Email or password is incorrect".
  - `NotAuthenticatedError(UserError)`, with message "Not authenticated".
- [X] T009 [P] Create src/pytodo/domain/user.py (data-model.md "User", research §8):
  - Constants `NAME_MAX_LENGTH=100`, `EMAIL_MAX_LENGTH=254`, `PASSWORD_MIN_LENGTH=8`, `PASSWORD_MAX_LENGTH=128`.
  - `normalize_email(raw) -> str` (strip and lowercase).
  - `validate_email(raw) -> str`: returns the normalized email. Rules: no whitespace, exactly one `@`, a non-empty local part, and a domain that contains `.` and doesn't start or end with `.`. It raises the codes from T005.
  - `validate_name(raw) -> str`.
  - `validate_password(password) -> None`: not trimmed.
  - A `@dataclass User(id, name, email, password_hash, created_at)` with the classmethod `register(name, email, password_hash)`, which uses `now()` from `pytodo.domain.todo`.
  - The messages are the API text from contracts/ui-contract.md without the trailing period, e.g. "Enter a valid email address" and "Password must be at least 8 characters".
- [X] T010 [P] Create src/pytodo/domain/session.py containing:
  - `SESSION_IDLE_LIMIT: Final = timedelta(days=7)`.
  - A `@dataclass Session(id: int | None, user_id: int, token_hash: str, created_at: datetime, last_used_at: datetime)` with `is_expired(self, at: datetime) -> bool` (`at - last_used_at >= SESSION_IDLE_LIMIT`).

### Ports and fakes

- [X] T011 Add three `Protocol` ports to src/pytodo/application/ports.py, documented as in data-model.md "Ports". Leave `TodoRepository` unchanged for now (US4 changes it).
  - `UserRepository`:
    - `add(user) -> User`: raises `EmailTakenError` on a duplicate email.
    - `get(user_id) -> User | None`.
    - `get_by_email(email) -> User | None`: takes an already-normalized email.
  - `SessionRepository`:
    - `add(session) -> Session`
    - `get_by_token_hash(token_hash) -> Session | None`
    - `touch(session_id, at) -> None`
    - `delete(session_id) -> None`
    - `delete_expired(before) -> int`: deletes sessions whose `last_used_at <= before`.
  - `PasswordHasher`: `hash(password) -> str` and `verify(password, password_hash) -> bool`.
- [X] T012 Extend tests/unit/fakes.py:
  - `InMemoryUserRepository`: stores copies and assigns ids; `add` raises `EmailTakenError` if the email is already stored.
  - `InMemorySessionRepository`: stores copies; exposes `.items` for assertions.
  - `FakePasswordHasher`: `hash(p)` returns `"fake$" + p`, and `verify` compares. It records `verify_calls` and `hash_calls` lists.
  - `FakeClock`: callable, returns `.now`, and has `advance(delta)`. It starts at an aware Asia/Jakarta datetime.

### Adapters

- [X] T013 [P] Create src/pytodo/adapters/security/scrypt_hasher.py with `ScryptPasswordHasher(n: int = 2**17, r: int = 8, p: int = 1)`, implementing `PasswordHasher` (research §1):
  - `hash`: a 16-byte `os.urandom` salt and `hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, maxmem=256 * 1024 * 1024, dklen=64)`. Returns `scrypt$n=<n>,r=<r>,p=<p>$<b64 salt>$<b64 key>`, using standard base64 without newlines.
  - `verify`: parses the stored string, using the parameters stored in it, and compares with `hmac.compare_digest`. It returns False on any parse error.
- [X] T014 [P] Create src/pytodo/adapters/persistence/user_repository.py:
  - `UserRecord(Base)` for table `users`: `id` (primary key, autoincrement), `name String(100)`, `email String(254) unique`, `password_hash String(255)`, `created_at`. Import `Base` from `sqlalchemy_repository`.
  - `SqlAlchemyUserRepository(sessions)`, implementing `UserRepository`, with one short-lived session per operation. Catch `sqlalchemy.exc.IntegrityError` on commit in `add` and raise `EmailTakenError`.
  - Reuse the `_to_db`/`_from_db` time conversions. Move them to a small shared helper in sqlalchemy_repository.py if needed, but keep the module import graph acyclic.
- [X] T015 [P] Create src/pytodo/adapters/persistence/session_repository.py:
  - `SessionRecord(Base)` for table `sessions`: `id`, `user_id` (ForeignKey `users.id`, `ondelete="CASCADE"`, indexed), `token_hash String(64) unique`, `created_at`, `last_used_at`.
  - `SqlAlchemySessionRepository(sessions)`, implementing every `SessionRepository` operation.

### Application: session checks

- [X] T016 Write the first part of tests/unit/test_auth_service.py: the session-checking tests, using the fakes from T012. It covers:
  - `start_session(user)` returns a URL-safe token of 43 or more characters, and stores a session whose `token_hash` is the SHA-256 hex digest of that token, not the token itself.
  - `authenticate(token)` returns the user and sets `last_used_at` to the clock time.
  - A session used on day 6 is still valid on day 12 (sliding expiry, FR-010).
  - A session idle for exactly 7 days raises `NotAuthenticatedError` and is deleted.
  - `authenticate(None)`, `authenticate("")` and an unknown token raise `NotAuthenticatedError`.
  - A session whose user no longer exists raises `NotAuthenticatedError`.
- [X] T017 Create src/pytodo/application/auth_service.py with `AuthService(users: UserRepository, sessions: SessionRepository, hasher: PasswordHasher, clock: Callable[[], datetime] = now)`:
  - `start_session(user) -> str`: uses `secrets.token_urlsafe(32)` and stores `hashlib.sha256(token.encode()).hexdigest()`.
  - `authenticate(token: str | None) -> User`.
  - Use only the standard library and the domain (Constitution I). The architecture test already guards this.

### HTTP and composition root

- [X] T018 Add `UserResponse` (`id`, `name`, `email`, `created_at`) to src/pytodo/adapters/http/schemas.py:
  - Each field has a description and examples as in contracts/openapi.yaml `User`, plus `from_domain(user)`.
  - Never include `password_hash`.
- [X] T019 Create src/pytodo/adapters/http/auth.py (research §2, §4) containing:
  - `SESSION_COOKIE = "pytodo_session"`.
  - `session_cookie = APIKeyCookie(name=SESSION_COOKIE, scheme_name="sessionCookie", auto_error=False, description=...)`, so `/docs` uses the scheme name from contracts/openapi.yaml.
  - `set_session_cookie(response, request, token)`: `httponly=True`, `samesite="lax"`, `path="/"`, `max_age=604800`, and `secure=request.url.scheme == "https"`.
  - `clear_session_cookie(response, request)`.
  - `make_current_user(auth: AuthService)`. It returns a dependency `current_user(request: Request, response: Response, token: Annotated[str | None, Security(session_cookie)]) -> User` that calls `auth.authenticate(token)` and then re-sets the cookie with a fresh `Max-Age`.
- [X] T020 Update src/pytodo/app.py:
  - Add the parameter `password_hasher: PasswordHasher | None = None` to `create_app` (default `ScryptPasswordHasher()`) and document it.
  - Import `user_repository` and `session_repository` so `Base.metadata.create_all` creates the `users` and `sessions` tables.
  - Build `SqlAlchemyUserRepository`, `SqlAlchemySessionRepository` and `AuthService`.
  - Add exception handlers:
    - `UserValidationError` → 422 `{"detail": [{"loc": ["body", field], "msg": message, "type": code}]}`.
    - `EmailTakenError` → 409 `{"detail": str(exc)}`.
    - `InvalidCredentialsError` → 401 `{"detail": str(exc)}`.
    - `NotAuthenticatedError` → 401 `{"detail": "Not authenticated"}`, and also clear the session cookie on that response.
    - `RequestValidationError` → 422 `{"detail": [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]}`. Drop `input`, `ctx` and `url`, so submitted values (passwords included) are never sent back (FR-009). This replaces FastAPI's default handler for every endpoint, and the shape still matches `ValidationErrorResponse`.
  - Add an `@app.middleware("http")` that sets `Cache-Control: no-store` on every response whose path starts with `/auth` or `/todos` (research §10).
- [X] T021 Create tests/integration/conftest.py with these fixtures:
  - `db_url(tmp_path)`.
  - `hasher`: `ScryptPasswordHasher(n=2**4)`.
  - `app(db_url, tmp_path, hasher)`: `create_app(db_url, web_dir=tmp_path / "no-web", password_hasher=hasher)`.
  - `client(app)`: a `TestClient`.
  - `make_user(db_url, hasher)`: a factory `make_user(email="ana@example.com", password="correct horse", name="Ana") -> User` that stores a user directly through `SqlAlchemyUserRepository` on the same database (used before sign-up exists).
  - Move the duplicated `db_url`/`client` fixtures out of tests/integration/test_todos_api.py.
  - Run `uv run pytest`. All the old tests and T005–T007 must pass, and T016 must pass.

**Checkpoint**: users and sessions can be stored and checked, but no endpoint uses them yet.
Every existing test still passes.

---

## Phase 3: User Story 1 - Log in with email and password (P1) 🎯 MVP

**Goal**: `/todos` requires a session. A user with an account logs in with email and password,
stays logged in across reloads, and sees the todo list. Login failures don't reveal whether an
email is registered.

**Independent Test**:
- With one account created through `make_user` (integration) or the fake repositories (unit):
  - `/todos` without a cookie is 401.
  - `POST /auth/login` with the right password sets the cookie, and `/todos` then works.
  - A wrong password and an unknown email give the identical 401.
- In the browser: the Log in card shows first, then the list after logging in.

### Tests for User Story 1

- [X] T022 [P] [US1] Add the login tests to tests/unit/test_auth_service.py. They cover:
  - `log_in(" Ana@Example.com ", "correct horse")` returns `(user, token)`, and the token authenticates.
  - A wrong password raises `InvalidCredentialsError`.
  - An unknown email raises `InvalidCredentialsError`, and the fake hasher's `verify_calls` shows a verification still happened (FR-008 timing).
  - Logging in deletes sessions that have been idle for 7 days or more (`delete_expired`).
  - Two logins give two different, independent tokens.
- [X] T023 [P] [US1] Create tests/integration/test_auth_api.py with the login tests. They cover:
  - `POST /auth/login` → 200 with a `UserResponse` body that has no `password_hash`.
  - The `Set-Cookie` header contains `pytodo_session=`, `HttpOnly`, `SameSite=lax`, `Path=/` and `Max-Age=604800`, and no `Secure` over http.
  - A wrong password and an unknown email both → 401 `{"detail": "Email or password is incorrect"}`.
  - An empty email or password → 422.
  - An extra field → 422.
  - `GET /auth/me` → 200 with a cookie, and → 401 `{"detail": "Not authenticated"}` without one.
  - `Cache-Control: no-store` is present on `/auth/login`, `/auth/me` and `/todos` responses.
  - A login body missing `email`, and one with a 129-character password, both give 422 responses whose text doesn't contain the submitted password, and whose items have exactly the keys `loc`, `msg` and `type`.
- [X] T024 [P] [US1] Update tests/integration/test_todos_api.py:
  - Every existing test runs through a logged-in `client`. Add an autouse fixture that calls `make_user()` and then `POST /auth/login`.
  - Add `test_requires_session`: a fresh `TestClient` gets 401 on GET/POST `/todos` and on GET/PATCH/DELETE `/todos/1`.
  - Add `test_expired_cookie_is_cleared`: after `DELETE FROM sessions`, a request → 401 with a `Set-Cookie` that clears `pytodo_session`.
- [X] T025 [P] [US1] Update tests/integration/test_openapi.py:
  - Add `("/auth/login", "post"): {"200", "401", "422"}` and `("/auth/me", "get"): {"200", "401"}` with tag `auth`.
  - Every `/todos` operation now also lists `"401"`, and its `security` is `[{"sessionCookie": []}]`. `components.securitySchemes.sessionCookie` has `type: apiKey`, `in: cookie` and `name: pytodo_session`.
  - Keep the tag check per operation (`todos` or `auth`).

### Implementation for User Story 1

- [X] T026 [US1] Add `log_in(email: str, password: str) -> tuple[User, str]` to src/pytodo/application/auth_service.py (research §9):
  - Normalize the email with `normalize_email`.
  - For an unknown email, call `hasher.verify(password, self._dummy_hash)` before raising `InvalidCredentialsError`. The dummy hash is computed once in `__init__` with `hasher.hash`.
  - On success, call `sessions.delete_expired(clock() - SESSION_IDLE_LIMIT)` and then `start_session`.
- [X] T027 [P] [US1] Add `LoginRequest` to src/pytodo/adapters/http/schemas.py:
  - `extra="forbid"`.
  - `email`: str, `min_length=1`, `max_length=254`, with a description and example.
  - `password`: str, `min_length=1`, `max_length=128`, not stripped.
- [X] T028 [US1] Create src/pytodo/adapters/http/auth_handlers.py with `AuthHandler(auth: AuthService)`:
  - `log_in(body: LoginRequest, request: Request, response: Response) -> UserResponse`: calls `auth.log_in` and `set_session_cookie`.
  - `me(user: User) -> UserResponse`: `user` comes from the `current_user` dependency.
  - Give both openapi examples like the existing handlers.
- [X] T029 [US1] Create src/pytodo/adapters/http/auth_routes.py with `create_auth_router(handler, current_user) -> APIRouter` (prefix `/auth`, tag `auth`):
  - `POST /login`: operation_id `log_in`, 200, responses 401 (`ErrorResponse`) and 422.
  - `GET /me`: operation_id `get_current_user`, responses 401.
  - The summary and description come from contracts/openapi.yaml.
  - Add `ErrorResponse` examples for each 401 text.
- [X] T030 [US1] Update src/pytodo/adapters/http/routes.py:
  - `create_router(handler, current_user)` passes `dependencies=[Depends(current_user)]` to the `/todos` `APIRouter`, so every todo operation needs a session and shows the cookie security scheme.
  - Add `401: _NOT_AUTHENTICATED` to every operation's `responses`. Its description is "No valid session (missing, unknown, expired or logged out).", with model `ErrorResponse`.
  - Update the descriptions to say "the current user's" where contracts/openapi.yaml does.
  - Change `delete_todo` in src/pytodo/adapters/http/handlers.py to return `None` (the route keeps `status_code=204` and `response_class=Response`), so the cookie refresh from the dependency is kept (research §4, FR-010).
- [X] T031 [US1] Update src/pytodo/app.py:
  - Build `current_user = make_current_user(auth)`, include `create_auth_router(AuthHandler(auth), current_user)`, and pass `current_user` to `create_router`.
  - Replace the API description with the one in contracts/openapi.yaml `info.description` (first paragraph), and set `version="0.2.0"`.
  - Add the `auth` entry to `openapi_tags`.
  - Run `uv run pytest`; T022–T025 must now pass.
- [X] T032 [P] [US1] Update frontend/src/api.js:
  - A 401 from any `/todos` call throws `new ApiError(401, 'Please log in again.')`.
  - Add `logIn(email, password)` (POST `/auth/login`). A 401 or 422 maps to `ApiError(401, 'Email or password is incorrect.')`; a network failure or 5xx maps to "Couldn't log in — please try again.".
  - Add `getCurrentUser()` (GET `/auth/me`; a 401 maps to `ApiError(401, …)`).
  - Keep the existing JSDoc style.
- [X] T033 [P] [US1] Update frontend/src/test/api.test.js. It covers:
  - The 401 mapping for `listTodos`.
  - `logIn` posts JSON to `/auth/login` and maps 200, 401, 422, 500 and a network error to the texts in contracts/ui-contract.md "Messages".
  - `getCurrentUser` returns the user on 200 and throws status 401 on 401.
- [X] T034 [P] [US1] Create frontend/src/test/AuthScreen.test.jsx with the Log in form tests (contracts/ui-contract.md "Log in form"). They cover:
  - The `h2` "Log in", the Email textbox focused, and the Password field.
  - An empty email submit shows "Please enter your email." without calling `onLogIn`; an empty password shows "Please enter your password.".
  - A rejected `onLogIn` (`ApiError` 401) shows "Email or password is incorrect.", keeps the email, and clears the password.
  - While pending, the button reads "Logging in…" and is disabled.
  - Enter submits.
- [X] T035 [US1] Create frontend/src/components/AuthScreen.jsx with the Log in form only for now:
  - Props: `onLogIn(email, password)`, which returns a promise, and `notice`, an optional string shown in an `Alert` above the form.
  - Build it from Card, Label, Input, Button and Alert, as laid out in contracts/ui-contract.md (Card ≤ 400 px wide; the form message has `role="alert"`; real `<label>`s; `aria-invalid` on the field the message refers to).
  - Client checks: non-empty email and password only. The email is trimmed before sending.
- [X] T036 [US1] Update frontend/src/App.jsx:
  - Add the state `auth = {status: 'checking' | 'anonymous' | 'signed-in' | 'unreachable', user}`.
  - On mount, call `getCurrentUser()`:
    - 200 → signed-in;
    - 401 → anonymous;
    - any other error → unreachable, which shows "Couldn't reach PyTodo." with a "Try again" Button in the existing `Empty` panel.
  - Only load todos when signed in.
  - Any `ApiError` with status 401 from a todo action or from the list load sets auth to anonymous with the notice "Please log in again.", and resets the todo state.
  - After `onLogIn` resolves: set signed-in, load the list fresh, and focus the New todo input.
- [X] T037 [US1] Update frontend/src/test/App.test.jsx:
  - Mock `/auth/me` as 200 in the existing tests' setup, so their expectations don't change.
  - Add tests:
    - `/auth/me` 401 shows the Log in card and no list.
    - Logging in shows the list.
    - A 401 on toggling a todo shows the Log in card with "Please log in again.".
    - A `/auth/me` network error shows "Couldn't reach PyTodo." and "Try again" retries.
  - Run `npm test -- --run` and `npm run lint` in frontend/.

**Checkpoint**: US1 is done. Every todo endpoint needs a login, and the web app shows the Log in
screen first. Accounts can only be created by the test fixtures, so ship together with US2.

---

## Phase 4: User Story 2 - Create an account (P2)

**Goal**: anyone can sign up with a name, email and password, and is logged in right away.
Duplicate emails (in any letter case) and invalid fields are refused with the contract
messages.

**Independent Test**: sign up through `POST /auth/signup` (or the Create an account form), land
on an empty list, log out by clearing the cookie, and log back in with the same email and
password.

### Tests for User Story 2

- [X] T038 [P] [US2] Create tests/unit/test_account_service.py, using the fake user repository and hasher. It covers:
  - `sign_up(" Ana ", "Ana@Example.com", "correct horse")` stores a user named `Ana`, with email `ana@example.com` and `password_hash == "fake$correct horse"`.
  - A short password raises `UserValidationError` with code `password_too_short`, and `hash_calls` stays empty (the password is checked before hashing).
  - Invalid name and email raise their codes.
  - Signing up again with `ANA@example.com` raises `EmailTakenError`.
- [X] T039 [P] [US2] Add the sign-up tests to tests/integration/test_auth_api.py. They cover:
  - `POST /auth/signup` → 201 `UserResponse`, with the email lowercased and the session cookie set; `GET /auth/me` then returns the user.
  - The same email in different case → 409 `{"detail": "An account with this email already exists"}`.
  - The 422 items name the field and carry the expected `type`:
    - name `"   "` → `name_required`;
    - email `bo@example` → `email_invalid`;
    - password `short` → `string_too_short` from Pydantic;
    - a 129-character password → `string_too_long`.
  - The 422 responses for `password: "short"` and a 129-character password don't contain the password anywhere in the response body.
  - The stored `users.password_hash` (read through SQLAlchemy) starts with `scrypt$` and doesn't contain the password (SC-005).
  - The new user can log in with the same email and password.
- [X] T040 [P] [US2] Extend tests/integration/test_openapi.py:
  - Add `("/auth/signup", "post"): {"201", "409", "422"}`.
  - Assert the `SignUpRequest` constraints: name 1–100, email at most 254, password 8–128, each with examples.

### Implementation for User Story 2

- [X] T041 [US2] Create src/pytodo/application/account_service.py with `AccountService(users: UserRepository, hasher: PasswordHasher)` and `sign_up(name, email, password) -> User`:
  - Call `validate_password` first, then `hasher.hash`, then `User.register`, then `users.add`.
  - Uniqueness relies on `users.add` raising `EmailTakenError`, so two simultaneous sign-ups with the same email end with exactly one winner (research §8).
  - The claim of existing todos is added in US4 (T070).
- [X] T042 [P] [US2] Add `SignUpRequest` to src/pytodo/adapters/http/schemas.py:
  - `extra="forbid"`.
  - `name`: str, `min_length=1`, `max_length=100`, not stripped by Pydantic so the domain reports `name_required` for blank names.
  - `email`: str, `max_length=254`.
  - `password`: str, `min_length=8`, `max_length=128`.
  - Descriptions and examples come from contracts/openapi.yaml.
- [X] T043 [US2] Add `sign_up(body: SignUpRequest, request, response) -> UserResponse` to src/pytodo/adapters/http/auth_handlers.py:
  - It calls `AccountService.sign_up`, then `AuthService.start_session`, then `set_session_cookie`.
  - `AuthHandler` now also takes the `AccountService`.
- [X] T044 [US2] Register `POST /auth/signup` in src/pytodo/adapters/http/auth_routes.py: operation_id `sign_up`, `status_code=201`, responses 409 (`ErrorResponse`, with an example) and 422.
- [X] T045 [US2] Wire `AccountService` into src/pytodo/app.py. Run `uv run pytest`; T038–T040 must now pass.
- [X] T046 [P] [US2] Add `nameError(name)`, `emailError(email)` and `passwordError(password)` to frontend/src/validation.js:
  - Same rules as research §8. Each returns the message from contracts/ui-contract.md, or `''`.
  - Name and email are passed in trimmed; the password is checked as typed.
  - Export `NAME_MAX = 100`, `EMAIL_MAX = 254`, `PASSWORD_MIN = 8` and `PASSWORD_MAX = 128`.
- [X] T047 [P] [US2] Add `signUp(name, email, password)` (POST `/auth/signup`) to frontend/src/api.js:
  - 409 → `ApiError(409, 'An account with this email already exists.')`, and the error carries `field: 'email'`.
  - 422 → the message for the item's field and type, with `field` set. Map name, email and password using the ui-contract texts.
  - A network failure or 5xx → "Couldn't create your account — please try again.".
- [X] T048 [P] [US2] Add tests to frontend/src/test/api.test.js and create frontend/src/test/validation.test.js:
  - Cover `signUp`'s 201, 409, 422 (per field) and 500 mappings.
  - Cover each validation function at its boundaries: 100/101-character names, 254/255-character emails, 7/8 and 128/129-character passwords, and the invalid email examples from T005.
- [X] T049 [P] [US2] Add the sign-up tests to frontend/src/test/AuthScreen.test.jsx. They cover:
  - "Create an account" switches to the `h2` "Create an account" with Name focused, carrying over the typed email; "I already have an account" switches back.
  - Each client-side message appears under its field with `aria-invalid="true"`, and focus moves to the first invalid field.
  - A 409 from `onSignUp` shows "An account with this email already exists." under Email.
  - The password is cleared after any error.
  - The hint "At least 8 characters" is linked to the password with `aria-describedby`.
- [X] T050 [US2] Add the Sign-up form and the switch to frontend/src/components/AuthScreen.jsx (contracts/ui-contract.md "Sign-up form"):
  - New prop `onSignUp(name, email, password)`.
  - Per-field `role="alert"` messages, using the validation.js functions from T046.
  - The submit button reads "Creating account…" while pending.
  - Server `ApiError`s that carry a `field` show under that field; others show as a form message.
- [X] T051 [US2] Pass `onSignUp` to `AuthScreen` in frontend/src/App.jsx. It calls `signUp` and, on success, behaves like a successful login. Run `npm test -- --run` and `npm run lint`.

**Checkpoint**: US1 and US2 are done. A new person can create an account and log in from the
browser.

---

## Phase 5: User Story 3 - Log out (P3)

**Goal**: a logged-in user can end the session on this device. Other devices stay logged in,
and nothing cached shows todos after logout.

**Independent Test**: log in on two clients (A and B). Logging out on A gives 401 on A's
`/todos` while B still gets 200. In the browser, after Log out, Back and reload both show the
Log in card.

### Tests for User Story 3

- [X] T052 [P] [US3] Add the logout tests to tests/unit/test_auth_service.py. They cover:
  - `log_out(token)` deletes only that session, and a second session of the same user still authenticates.
  - `log_out(None)` and `log_out("unknown")` do nothing and don't raise.
- [X] T053 [P] [US3] Add the logout tests to tests/integration/test_auth_api.py. They cover:
  - `POST /auth/logout` → 204 with a `Set-Cookie` that clears `pytodo_session` (`Max-Age=0`); `/todos` with the old cookie → 401.
  - A second `TestClient` logged in as the same user still gets 200.
  - Logout without a cookie → 204.
- [X] T054 [P] [US3] Extend tests/integration/test_openapi.py with `("/auth/logout", "post"): {"204"}`.

### Implementation for User Story 3

- [X] T055 [US3] Add `log_out(token: str | None) -> None` to src/pytodo/application/auth_service.py. It looks the session up by token hash and deletes it if found.
- [X] T056 [US3] Add `log_out(request: Request, token: Annotated[str | None, Security(session_cookie)]) -> Response` to src/pytodo/adapters/http/auth_handlers.py, and register `POST /auth/logout` in src/pytodo/adapters/http/auth_routes.py:
  - The handler builds `Response(status_code=204)`, calls `clear_session_cookie` on it, and returns it.
  - Route: operation_id `log_out`, `status_code=204`, `response_class=Response`.
  - Run `uv run pytest`.
- [X] T057 [P] [US3] Add `logOut()` (POST `/auth/logout`) to frontend/src/api.js. It resolves even on failure, because the UI logs out either way (ui-contract "Which screen is shown"). Add a test to frontend/src/test/api.test.js.
- [X] T058 [P] [US3] Create frontend/src/components/AccountBar.jsx with props `user` and `onLogOut`:
  - It shows "Signed in as **{name}**", truncated with an ellipsis and the full name in `title`.
  - It has a "Log out" `Button` (outline variant), disabled while the request runs.
  - Use Tailwind utilities and theme variables only.
- [X] T059 [US3] Update frontend/src/App.jsx:
  - Render `AccountBar` between the `h1` and `NewTodoForm` when signed in.
  - `onLogOut` calls `logOut()`, then sets auth to anonymous (no notice), clears the todo state, and moves focus to the Log in form's Email input.
- [X] T060 [US3] Add tests to frontend/src/test/App.test.jsx:
  - The name appears in the account bar.
  - Log out shows the Log in card with Email focused, even when the logout request fails.
  - After logout, no todo titles remain in the document.
  - Run `npm test -- --run` and `npm run lint`.

**Checkpoint**: US1–US3 are done.

---

## Phase 6: User Story 4 - See only my own todos (P4)

**Goal**: every todo belongs to one user, and each user only lists, views, changes and deletes
their own. Todos that existed before this feature go to the first account whose sign-up
completes (FR-017).

**Independent Test**: accounts A and B. A creates "Pay rent". B's list is empty, and B gets
404 `Todo <id> not found` on GET, PATCH and DELETE of it. An old-schema database file with
todos is upgraded at startup; the first sign-up lists them and the second doesn't.

### Tests for User Story 4

- [X] T061 [P] [US4] Update tests/unit/test_todo.py and tests/unit/test_todo_service.py for owner scoping:
  - `Todo.create(owner_id=1, title=…)` sets `owner_id`.
  - Every `TodoService` call takes `owner_id` first.
  - Owner 2 gets `TodoNotFoundError` for owner 1's todo on `get`, `update` and `delete`, and owner 2's `list` excludes it.
  - Update `InMemoryTodoRepository` in tests/unit/fakes.py: owner-aware `get`, `list` and `delete`, plus `claim_unowned(owner_id) -> int`.
- [X] T062 [P] [US4] Add to tests/unit/test_account_service.py:
  - `sign_up` calls `todos.claim_unowned(new_user.id)`. The fake todo repository holds two todos with `owner_id=None`; after the first sign-up both belong to user 1, and a second sign-up claims 0.
- [X] T063 [P] [US4] Add the cross-user tests to tests/integration/test_todos_api.py:
  - Two logged-in clients A and B, created through `/auth/signup`. B's list excludes A's todo.
  - B's GET, PATCH and DELETE on A's todo → 404 `{"detail": "Todo <id> not found"}`, and A's todo is unchanged afterwards.
  - A todo B creates appears only in B's list.
  - The response bodies have no `owner_id` key.
- [X] T064 [P] [US4] Create tests/integration/test_schema_upgrade.py:
  - Build a SQLite file with the old `todos` schema, using the `CREATE TABLE todos (...)` exactly as in feature 001 (no `owner_id`), holding 2 rows.
  - Call `create_app` on it twice; the second call checks the upgrade is idempotent.
  - Assert that `PRAGMA table_info(todos)` includes `owner_id` and that the `ix_todos_owner_id` index exists.
  - Assert that both rows are kept with `owner_id IS NULL`.
  - Then sign up user A, whose `/todos` lists both, and user B, whose `/todos` is `[]`.

### Implementation for User Story 4

- [X] T065 [US4] Update src/pytodo/domain/todo.py:
  - Add the field `owner_id: int | None` (documented: `None` only for rows created before accounts and not yet claimed).
  - Change the signature to `Todo.create(owner_id: int, title: str, description: str | None = None)`.
- [X] T066 [US4] Update the `TodoRepository` port in src/pytodo/application/ports.py (data-model.md "Ports"):
  - `get(owner_id, todo_id)`, `list(owner_id)` and `delete(owner_id, todo_id)` match only that owner's rows.
  - New `claim_unowned(owner_id) -> int`.
  - Update the docstrings.
- [X] T067 [US4] Update src/pytodo/application/todo_service.py:
  - Every public method takes `owner_id: int` as its first parameter and passes it to the repository.
  - `create` passes it to `Todo.create`.
  - Update the docstrings to say another owner's todo raises `TodoNotFoundError`.
- [X] T068 [US4] Update src/pytodo/adapters/persistence/sqlalchemy_repository.py:
  - Add `TodoRecord.owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True, default=None)`. The index name must be `ix_todos_owner_id`, matching research §6.
  - Map `owner_id` in `_to_domain` and `add`.
  - Filter by `owner_id` in `get` (`select ... where id == todo_id and owner_id == owner_id`), `list` and `delete`.
  - Implement `claim_unowned` as a single `update(TodoRecord).where(TodoRecord.owner_id.is_(None)).values(owner_id=owner_id)` and return `rowcount`.
- [X] T069 [US4] Create src/pytodo/adapters/persistence/schema.py with `upgrade_schema(engine) -> None` (research §6):
  - Use `sqlalchemy.inspect(engine)`. If the `todos` table exists without an `owner_id` column, run `ALTER TABLE todos ADD COLUMN owner_id INTEGER REFERENCES users(id)` and `CREATE INDEX IF NOT EXISTS ix_todos_owner_id ON todos (owner_id)` in one `engine.begin()` block.
  - Otherwise do nothing.
- [X] T070 [US4] Update src/pytodo/application/account_service.py:
  - `AccountService` also takes `todos: TodoRepository`.
  - After `users.add`, `sign_up` calls `todos.claim_unowned(user.id)`.
  - Document the two-transaction trade-off from research §7 in the docstring.
- [X] T071 [US4] Update src/pytodo/adapters/http/handlers.py:
  - Each `TodoHandler` method takes `user: Annotated[User, Depends(current_user)]` and passes `user.id` to the service. `create_router(handler, current_user)` registers the routes; `TodoHandler.__init__` stores the `current_user` dependency so it can be used in the method signatures.
  - Keep the router-level `dependencies=[Depends(current_user)]` from T030. FastAPI runs the dependency once per request, and `/docs` shows the security scheme once.
- [X] T072 [US4] Update src/pytodo/app.py:
  - Call `upgrade_schema(engine)` right after `Base.metadata.create_all(engine)`.
  - Pass the todo repository to `AccountService`.
  - Run `uv run pytest`; T061–T064 must now pass, and all earlier tests must still pass.

**Checkpoint**: all four stories are done, and users are isolated from each other.

---

## Phase 7: Polish and cross-cutting concerns

- [X] T073 [P] Update README.md:
  - Accounts: sign up, log in and log out; sessions last 7 days after last use.
  - The first sign-up after upgrading receives all existing todos.
  - Advise backing up `pytodo.db` before upgrading.
  - The dev proxy now covers `/auth`.
  - Remove any "no authentication" wording.
- [X] T074 [P] Search src/ and frontend/src/ for leftover single-user wording (e.g. "No authentication", "single user") and update it, including docstrings in src/pytodo/__init__.py and src/pytodo/app.py.
- [X] T075 Run `uv run ruff check .` and `uv run ruff format --check .`. Fix every finding, especially missing docstrings (Constitution II).
- [X] T076 In frontend/, run `npm test -- --run`, `npm run lint` and `npm run build`. Check that `theme.test.js` and `contrast.test.js` still pass, with no hard-coded colors in AuthScreen.jsx or AccountBar.jsx.
- [ ] T077 Run quickstart.md §2–§5 by hand against a copy of the real database (`cp pytodo.db.bak /tmp/... ` or use `PYTODO_DATABASE_URL`):
  - the upgrade;
  - the curl walkthrough, including `Cache-Control: no-store` and the two-device logout;
  - the browser walkthrough at 320 px, keyboard only;
  - `/docs`.
  Record the results, final test counts and any deviations in the `## Results` section of specs/004-user-login/quickstart.md.
- [X] T078 Confirm SC-006 in the Results section: time `POST /auth/login` against the production-cost hasher (e.g. `curl -w '%{time_total}'`), and record that it is under 2 s.

---

## Dependencies

**Phases**: Setup (T001–T004) → Foundational (T005–T021) → US1 (T022–T037) → US2 (T038–T051)
→ US3 (T052–T060) → US4 (T061–T072) → Polish (T073–T078).

**Story dependencies**:
- **US1** depends only on Foundational.
- **US2** depends on US1, because it reuses `AuthHandler`, the auth router, `AuthScreen` and the App auth state.
- **US3** depends on US1. It is independent of US2 on the backend, but its frontend tests assume the US1 App auth state.
- **US4** depends on US2, because the claim runs in `sign_up` and the cross-user tests create accounts through `/auth/signup`. It is independent of US3.
- So US3 and US4 can be built in parallel after US2.

**Release gate**:
- US1 + US2 make a usable app for **one** person.
- Before a second person signs up, US4 must be done. Until then every logged-in user sees every
  todo (FR-012).

**Within each phase**:
- Tests come before implementation.
- Domain → ports → services → adapters → `app.py` wiring → frontend.
- The `app.py` tasks (T020, T031, T045, T072) are sequential, because they edit the same file.

## Parallel execution examples

- **Foundational**:
  - T005, T006 and T007 (three new test files) together.
  - Then T009, T010, T013, T014 and T015 (five new files) together after T008 and T011.
- **US1**:
  - T022, T023, T024 and T025 (four test files) together.
  - Backend T026–T031 runs alongside frontend T032–T034. Then T035 → T036 → T037.
- **US2**: T038, T039 and T040 together. T042, T046, T047 and T048 together; T049 can be written alongside them.
- **US3**: T052, T053 and T054 together. T057 and T058 together.
- **US4**: T061, T062, T063 and T064 together. Then T065 → T066 → T067 → T068, with T069 alongside T068.

## Implementation strategy

1. **MVP**: Setup + Foundational + US1 + US2. This is the smallest release a real user can use:
   sign up, log in and stay logged in. Stop and validate it with quickstart §3 (the
   sign-up and login lines) and §4 steps 1–4.
2. **Increment 2**: US3 (log out per device). Validate with quickstart §3 (the logout lines)
   and §4 step 6.
3. **Increment 3**: US4 (isolation and the upgrade of existing todos). Validate with
   quickstart §2, §3 (the Bo lines) and §4 step 5. This increment is required before more than
   one person uses the app.
4. **Polish** (T073–T078), then `/speckit-analyze` before merging.

## Phase 8: Convergence

- [X] T079 CRITICAL: Give `_owned()` in src/pytodo/adapters/persistence/sqlalchemy_repository.py the return type `Select[tuple[TodoRecord]]` (import `Select` from `sqlalchemy`) and remove its `# noqa: ANN202`, per Constitution II (contradicts)

## Phase 9: Convergence

- [X] T080 Update the Project Structure tree in specs/004-user-login/plan.md to the renamed todo adapters (`sqlalchemy_repository.py` → `todo_repository.py`, `handlers.py` → `todo_handlers.py`, `routes.py` → `todo_routes.py`), and add the rename to the deviations list under Results in quickstart.md, per plan: Project Structure (contradicts)
