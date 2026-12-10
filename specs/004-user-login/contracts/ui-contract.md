# UI Contract: Login, Sign-up and Log out

This contract extends the single-page web app from
[../../002-todo-web-app/contracts/ui-contract.md](../../002-todo-web-app/contracts/ui-contract.md),
restyled in feature 003. The todo screen keeps every element, name and text it has today.
This file adds:
- the auth screen;
- the account bar on the todo screen;
- the rules for switching between the two.

All new controls are the shadcn/ui components already in `frontend/src/components/ui/`:
Card, Label, Input, Button and Alert (Constitution Principle V).

**Backend contract**: [openapi.yaml](./openapi.yaml).

## Which screen is shown

| Situation | Screen |
|-----------|--------|
| Page load, while `GET /auth/me` is pending | "Loading…" panel (the same Empty panel the list uses). |
| `GET /auth/me` → 200 | Todo screen, with the account bar. |
| `GET /auth/me` → 401 | Auth screen, Log in form. |
| `GET /auth/me` fails otherwise (network, 5xx) | "Couldn't reach PyTodo." with a `button` "Try again". |
| Successful login or sign-up | Todo screen. The list loads fresh, and focus moves to the New todo input. |
| Any `/todos` request → 401 | Auth screen, Log in form, with the notice "Please log in again." Whatever the user was typing in the todo screen is discarded. |
| Log out | Auth screen, Log in form, and focus on the Email input. Shown even if the logout request fails: the cookie is cleared on the next 401 anyway. |

There is no URL routing. Every screen is at `/`, and the back button never shows todos after
logout.

## Auth screen

A single centered Card (≤ 400 px wide) under the `h1` "PyTodo".

### Log in form (default)

| Element | Role / name | Behavior |
|---------|-------------|----------|
| Heading | `h2` "Log in" | |
| Email | `textbox` "Email" (`type="email"`, `autocomplete="email"`) | Focused when the form appears. |
| Password | `textbox`-like password field "Password" (`type="password"`, `autocomplete="current-password"`) | |
| Submit | `button` "Log in" | Disabled and labeled "Logging in…" while the request runs. Enter in either field submits. |
| Form message | `role="alert"` above the submit button | See the messages table. |
| Switch | `button` (link style) "Create an account" | Shows the Sign-up form. The typed email is carried over. |

### Sign-up form

| Element | Role / name | Behavior |
|---------|-------------|----------|
| Heading | `h2` "Create an account" | |
| Name | `textbox` "Name" (`autocomplete="name"`) | Focused when the form appears. |
| Email | `textbox` "Email" (`type="email"`, `autocomplete="email"`) | |
| Password | password field "Password" (`autocomplete="new-password"`), with the hint "At least 8 characters" linked by `aria-describedby` | |
| Submit | `button` "Create account" | Disabled and labeled "Creating account…" while the request runs. |
| Field messages | `role="alert"` under each field | See the messages table. |
| Switch | `button` (link style) "I already have an account" | Shows the Log in form. The typed email is carried over. |

**Validation**:
- The client checks all fields on submit and doesn't send the request if any check fails.
  Focus moves to the first invalid field, which gets `aria-invalid="true"`.
- The server's 409 and 422 answers are shown the same way, on the matching field.
- The password field is never refilled after an error.
- The typed email is kept after any error (spec edge case "Service unavailable").

## Messages

| When | Where | Text |
|------|-------|------|
| Log in, empty email | Form message | "Please enter your email." |
| Log in, empty password | Form message | "Please enter your password." |
| Log in → 401 | Form message | "Email or password is incorrect." |
| Log in → 422 (e.g. email over 254 or password over 128 characters) | Form message | "Email or password is incorrect." |
| Sign-up, name empty or only spaces | Under Name | "Name is required." |
| Sign-up, name over 100 characters | Under Name | "Name can be at most 100 characters." |
| Sign-up, email invalid | Under Email | "Enter a valid email address." |
| Sign-up, email over 254 characters | Under Email | "Email can be at most 254 characters." |
| Sign-up → 409 | Under Email | "An account with this email already exists." |
| Sign-up, password under 8 characters | Under Password | "Password must be at least 8 characters." |
| Sign-up, password over 128 characters | Under Password | "Password can be at most 128 characters." |
| Network failure or 5xx on log in | Form message | "Couldn't log in — please try again." |
| Network failure or 5xx on sign-up | Form message | "Couldn't create your account — please try again." |
| Session ended (401 on `/todos`) | Alert above the Log in form | "Please log in again." |

## Account bar (todo screen)

This is one row between the `h1` and the New todo form.

| Element | Role / name | Behavior |
|---------|-------------|----------|
| User name | text "Signed in as **Ana**" | Long names are truncated with an ellipsis and show in full in the `title` attribute. |
| Log out | `button` "Log out" (outline variant) | Calls `POST /auth/logout`, then shows the auth screen. Disabled while the request runs. |

## Accessibility and layout

- Everything is reachable and operable by keyboard alone, and every control has a visible
  focus ring from the shadcn theme (FR-016).
- Labels are real `<label>` elements tied to their inputs. Placeholder text is not used as a
  label.
- Layout works at 320 px and up with no horizontal scrolling. The auth Card fills the width,
  minus padding, below 440 px.
- No hard-coded colors. Messages use the default `Alert`, the same as the New todo form and
  todo row messages. Red stays reserved for "Yes, delete" (feature 003 FR-004, enforced by
  `theme.test.js`).
