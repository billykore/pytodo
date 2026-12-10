# Quickstart: Validate User Login

How to check that the feature works end to end. The endpoint shapes are in
[contracts/openapi.yaml](./contracts/openapi.yaml), the screens in
[contracts/ui-contract.md](./contracts/ui-contract.md), and the stored data in
[data-model.md](./data-model.md).

## Prerequisites

- `uv` with Python 3.14, and Node 22.22+ or 24.15+ (same as features 001–003).
- From the repo root: `uv sync` and `cd frontend && npm ci`.

## 1. Automated checks

```bash
uv run pytest                    # unit + integration, including the auth and upgrade tests
uv run ruff check .              # includes docstring rules (Principle II)
cd frontend && npm test -- --run && npm run lint
```

Expected: everything passes. Scenarios that must be covered:

| Spec item | Test level |
|-----------|-----------|
| US1-2/3/4, FR-008: login succeeds; wrong password and unknown email give the same 401 | unit (`AuthService`) + integration |
| US2-1…5, FR-003…007: sign-up rules and the duplicate email (any case) | unit (`User`, `AccountService`) + integration |
| FR-010: a session used on day 6 is still valid on day 12; one idle for 7 days is refused | unit (`AuthService`, injected clock) |
| FR-011, US3-3: logging out one session leaves a second session working | unit + integration |
| FR-012/013, US4: user B gets 404 for user A's todo on GET, PATCH and DELETE, and B's list is empty | integration |
| FR-017: an old-schema database with todos is upgraded at startup; the first sign-up owns them and the second doesn't | integration |
| SC-005: the stored `password_hash` is not the password and starts with `scrypt$` | integration |
| UI contract messages and screen switching, including 401 → "Please log in again." | frontend (Vitest) |

## 2. Upgrade an existing database (FR-017)

Back up your data first: `cp pytodo.db pytodo.db.bak`.

```bash
sqlite3 pytodo.db 'select count(*) from todos'   # note N
uv run pytodo                                    # startup adds todos.owner_id
sqlite3 pytodo.db '.schema todos'                # shows owner_id INTEGER … REFERENCES users (id)
```

Expected:
- The server starts without errors, and no todo is lost.
- Until the first sign-up, every row has `owner_id` NULL.

## 3. API walkthrough (server running on :8000)

```bash
B=http://127.0.0.1:8000
curl -i $B/todos                                             # 401 {"detail":"Not authenticated"}

curl -i -c ana.txt -H 'Content-Type: application/json' \
  -d '{"name":"Ana","email":"Ana@Example.com ","password":"correct horse"}' \
  $B/auth/signup                                             # 201, email "ana@example.com", Set-Cookie pytodo_session=…; HttpOnly; SameSite=lax
curl -b ana.txt $B/todos                                     # the N existing todos, now Ana's

curl -i -H 'Content-Type: application/json' \
  -d '{"name":"Ana 2","email":"ana@example.com","password":"12345678"}' \
  $B/auth/signup                                             # 409 "An account with this email already exists"
curl -i -H 'Content-Type: application/json' \
  -d '{"name":"Bo","email":"bo@example","password":"short"}' \
  $B/auth/signup                                             # 422 for password (Pydantic checks run before the domain's email rule)

curl -i -H 'Content-Type: application/json' \
  -d '{"email":"ana@example.com","password":"wrong pass"}' $B/auth/login     # 401 "Email or password is incorrect"
curl -i -H 'Content-Type: application/json' \
  -d '{"email":"nobody@example.com","password":"wrong pass"}' $B/auth/login  # identical 401

curl -s -c bo.txt -H 'Content-Type: application/json' \
  -d '{"name":"Bo","email":"bo@example.com","password":"12345678"}' $B/auth/signup
curl -b bo.txt $B/todos                                      # [] (Bo gets none of the old todos)
curl -i -b bo.txt $B/todos/1                                 # 404 "Todo 1 not found" (Ana's todo)

curl -s -c ana2.txt -H 'Content-Type: application/json' \
  -d '{"email":"ana@example.com","password":"correct horse"}' $B/auth/login  # second device
curl -i -b ana.txt -X POST $B/auth/logout                    # 204, Set-Cookie … Max-Age=0
curl -i -b ana.txt $B/todos                                  # 401 (this device logged out)
curl -i -b ana2.txt $B/todos                                 # 200 (other device still in)
```

Also check:
- Every response above carries `Cache-Control: no-store`.
- `sqlite3 pytodo.db 'select email, password_hash from users'` shows only `scrypt$…`
  hashes, never a password.

## 4. Web app walkthrough

Build and serve with `cd frontend && npm run build && cd .. && uv run pytodo`, then open
http://127.0.0.1:8000. Alternatively, run `npm run dev`; its proxy forwards `/auth` and
`/todos`.

1. **Login gate**: a fresh browser shows the **Log in** card, and no todos are visible.
2. **Validation**: submit empty fields and see "Please enter your email." Enter a wrong
   password and see "Email or password is incorrect."; the email stays filled in and the
   password is cleared.
3. **Sign-up**: choose **Create an account** and sign up with a 7-character password; see
   "Password must be at least 8 characters." Fix it and submit; you land on an empty list
   with "Signed in as …" and **Log out**.
4. **Persistence**: add a todo and reload; you're still logged in and the todo is there.
5. **Second browser**: in a private window, log in as another user. Their list doesn't show
   the first user's todo.
6. **Log out**: log out in the first window, then press Back and reload; the Log in card is
   still shown. The private window is still logged in.
7. **Session ended**: delete the `pytodo_session` row for the private window
   (`sqlite3 pytodo.db 'delete from sessions'`), then tick a todo there. The app shows the
   Log in card with "Please log in again."
8. **Keyboard and layout**: do steps 1–3 by keyboard only at 320 px width (DevTools); every
   control is reachable, its focus is visible, and nothing scrolls sideways.

## 5. Docs

Open http://127.0.0.1:8000/docs:
- The **auth** tag lists sign-up, log in, log out and the current user.
- Every **todos** operation shows the `sessionCookie` lock and a 401 response (Principle III).

## Results

Run on 2026-12-08 by `/speckit-implement`.

**Baseline (T001, before any change)**: `uv run pytest` 61 passed; `uv run ruff check .` clean;
frontend `npm test -- --run` 100 passed in 5 files; `npm run lint` clean.

**After implementation**: `uv run pytest` 158 passed; `uv run ruff check .` and
`ruff format --check .` clean; frontend `npm test -- --run` 167 passed in 7 files;
`npm run lint` clean; `npm run build` OK (JS 294 kB, 96 kB gzip; CSS 34 kB).

**§2 upgrade (T077)**: run on a copy of the real `pytodo.db` (1 todo, "Buy water") served on
port 8765. Startup added `todos.owner_id` and `ix_todos_owner_id`; the todo was kept with
`owner_id` NULL.

**§3 API walkthrough (T077)**: every line behaved as written.
- No cookie → 401. Sign-up → 201 with the email lowercased; the cookie is `HttpOnly; Max-Age=604800; Path=/; SameSite=lax`.
- Ana (first sign-up) received "Buy water". Bo's list was empty, and Bo got 404 on GET, PATCH and DELETE of it.
- Duplicate email → 409. Wrong password and unknown email gave the identical 401.
- Logout → 204 with `Max-Age=0`. That device then got 401 while Ana's second session got 200.
- Every response had `Cache-Control: no-store`. The stored hashes start `scrypt$n=131072,r=8,p=1$`.
- `/openapi.json` lists the 4 `/auth` operations, and the `/todos` operations require `sessionCookie`.

**§4 browser walkthrough**: not run by `/speckit-implement`. Vitest covers the same flows
(login gate, validation messages, sign-up, 401 → "Please log in again.", logout), but the
320 px keyboard-only pass still needs a person.

**SC-006 (T078)**: at production scrypt cost, `POST /auth/login` took 0.246–0.249 s (3 runs)
and `POST /auth/signup` 0.264 s, well under 2 s.

**Deviations from tasks.md**:
- The todo adapters were renamed to match the auth ones: `persistence/sqlalchemy_repository.py`
  → `todo_repository.py`, `http/handlers.py` → `todo_handlers.py`, `http/routes.py` →
  `todo_routes.py`. Tasks written before the rename (T018, T068, T071, T079 and others) still use
  the old names.
- `current_user` is a module-level dependency (`adapters/http/auth.py`) that reads
  `AuthService` from `app.state.auth`, exposed as `CurrentUser`, instead of a dependency
  built by `make_current_user(auth)` and stored on `TodoHandler` (T019, T071). This keeps the
  handler signatures static.
- The todo screen moved from `App.jsx` to `components/TodoScreen.jsx` (not in plan.md).
  `App.jsx` is now the auth shell, so logging out discards all todo state by unmounting it.
- `tests/integration/test_web_app.py` changed, although the plan said it wouldn't: `/todos`
  now answers 401 until login, so the test logs in, and checks the 401 body when no web app
  is mounted.
- Auth messages use the default `Alert`, not red text. Feature 003's `theme.test.js`
  reserves red for "Yes, delete"; ui-contract.md was corrected to match.
- Existing App and TodoItem tests count only todo requests (`calls(fetch)` skips the
  initial `/auth/me`); their expectations are otherwise unchanged.
