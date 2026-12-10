# Feature Specification: User Login

**Feature Branch**: `004-user-login`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Develop login feature for this app. User must login using email and password. Password must be at least 8 characters, email must be unique and valid. User has email and name"

## Clarifications

### Session 2026-12-08

- Q: What happens to todos that existed before login was added (they belong to no user)? → A: They are assigned to the first account created after the upgrade.
- Q: Should repeated failed logins be limited or locked? → A: No limit in this phase.
- Q: How long does a login last? → A: Until 7 days pass without use; each use resets the 7 days.
- Q: Who is allowed to create an account? → A: Anyone who can open the app (open sign-up).
- Q: What does "Log out" end when a user is logged in on several devices? → A: Only the current device's session; other devices stay logged in.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log in with email and password (Priority: P1)

A person with a PyTodo account opens the app, enters their email and password on a login
screen, and is taken to their todo list. Until they log in, they cannot see or change any
todos.

**Why this priority**: Logging in is the feature itself; without it nothing else in this
spec has a purpose.

**Independent Test**: With one account already in the system, open the app, confirm the
login screen is shown instead of the todo list, log in with the right email and password,
and confirm the todo list appears; try a wrong password and confirm access is refused.

**Acceptance Scenarios**:

1. **Given** a user who is not logged in, **When** they open the app, **Then** the login
   screen is shown and no todos are visible.
2. **Given** an account for `ana@example.com`, **When** the user enters that email and the
   correct password and submits, **Then** they see their todo list.
3. **Given** an account for `ana@example.com`, **When** the user enters a wrong password,
   **Then** they stay on the login screen and see "Email or password is incorrect".
4. **Given** no account for `nobody@example.com`, **When** the user tries to log in with
   it, **Then** they see the same "Email or password is incorrect" message, so the screen
   never reveals whether an email is registered.
5. **Given** the login screen, **When** the user submits with an empty email or password,
   **Then** nothing is sent and an inline message says which field is required.
6. **Given** a logged-in user, **When** they reload the page, **Then** they remain logged
   in and still see their todo list.

---

### User Story 2 - Create an account (Priority: P2)

A new person signs up by giving their name, email and a password, and is then logged in.

**Why this priority**: Login needs accounts to exist; sign-up is how they are made. It is
P2 because login can be tested with an account created another way.

**Independent Test**: Sign up with a new email, confirm the user lands on an empty todo
list, log out, and log back in with the same email and password.

**Acceptance Scenarios**:

1. **Given** the sign-up screen, **When** the user enters name "Ana", email
   `ana@example.com` and an 8-character password, **Then** the account is created and the
   user is logged in to an empty todo list.
2. **Given** an existing account for `ana@example.com`, **When** someone signs up with
   `Ana@Example.com`, **Then** sign-up is refused with "An account with this email already
   exists".
3. **Given** the sign-up screen, **When** the password has fewer than 8 characters,
   **Then** sign-up is refused with a message stating the 8-character minimum.
4. **Given** the sign-up screen, **When** the email is not a valid address (e.g.,
   `ana@`, `ana.example.com`), **Then** sign-up is refused with "Enter a valid email
   address".
5. **Given** the sign-up screen, **When** the name is empty or whitespace only, **Then**
   sign-up is refused with "Name is required".

---

### User Story 3 - Log out (Priority: P3)

A logged-in user ends their session, for example on a shared computer.

**Why this priority**: Important for safety on shared devices, but the core flow works
without it.

**Independent Test**: Log in, log out, confirm the login screen is shown, and confirm
reloading or going back does not show the todo list.

**Acceptance Scenarios**:

1. **Given** a logged-in user, **When** they choose "Log out", **Then** the login screen
   is shown.
2. **Given** a user who has just logged out, **When** they reload or use the browser's
   back button, **Then** they still see the login screen, not their todos.
3. **Given** a user logged in on a phone and a laptop, **When** they log out on the
   laptop, **Then** the phone stays logged in and still shows their todos.

---

### User Story 4 - See only my own todos (Priority: P4)

Each user's todos belong to them. One user never sees or changes another user's todos.

**Why this priority**: With more than one account, privacy between users is required, but
it can be built after the login flow itself.

**Independent Test**: Create accounts A and B, add a todo as A, log in as B, and confirm
B's list does not show it and B cannot open, change or delete it.

**Acceptance Scenarios**:

1. **Given** user A has a todo "Pay rent", **When** user B logs in, **Then** B's list does
   not include "Pay rent".
2. **Given** user B is logged in, **When** B tries to view, edit or delete A's todo by its
   identifier, **Then** the request is refused as if the todo does not exist.
3. **Given** a logged-in user, **When** they add a todo, **Then** it belongs to them and
   appears only in their list.

---

### Edge Cases

- **Email case and spaces**: emails are compared case-insensitively and leading/trailing
  spaces are trimmed, so `Ana@Example.com ` and `ana@example.com` are the same account.
- **Password spaces**: passwords are used exactly as typed (not trimmed); a password of
  8 spaces counts as 8 characters.
- **Very long input**: emails longer than 254 characters, names longer than 100 characters
  and passwords longer than 128 characters are refused with a clear message.
- **Two sign-ups with the same email at the same moment**: exactly one succeeds; the other
  gets "An account with this email already exists".
- **Session expired while using the app**: the next action sends the user to the login
  screen with "Please log in again"; any text they were typing is not silently saved.
- **Many failed logins in a row**: each attempt gets the same "Email or password is
  incorrect" message; there is no lockout or waiting period, and a correct login after
  any number of failures succeeds.
- **Request to the todo service without being logged in**: refused; no todo data is
  returned.
- **Service unavailable during login or sign-up**: a plain-language message is shown
  (e.g., "Couldn't log in — please try again") and the typed email is kept.
- **Todos created before this feature** (which belong to no user): they are given to the
  first account whose sign-up completes (FR-017); later accounts start with an empty list.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST require a user to log in before they can see, create,
  change or delete any todo.
- **FR-002**: Users MUST log in with their email address and password.
- **FR-003**: Anyone who can open the app MUST be able to create an account by giving a
  name, email and password; no invitation or approval is needed, and there is no limit on
  the number of accounts.
- **FR-004**: The system MUST accept an email only if it is a valid address (one `@`, a
  non-empty local part, and a domain containing a dot), at most 254 characters, after
  trimming spaces.
- **FR-005**: Each email MUST belong to at most one account, compared case-insensitively.
- **FR-006**: Passwords MUST be at least 8 and at most 128 characters long.
- **FR-007**: Names MUST be 1–100 characters after trimming spaces.
- **FR-008**: A failed login MUST show the same message whether the email is unknown or
  the password is wrong.
- **FR-009**: Passwords MUST never be stored, logged or shown in readable form; only a
  one-way protected form is kept.
- **FR-010**: A successful login or sign-up MUST keep the user logged in across page
  reloads until they log out or 7 days pass without the session being used; every use of
  the app while logged in resets the 7 days.
- **FR-011**: Users MUST be able to log out, after which that device's session can no
  longer be used to reach their todos. A user MAY be logged in on several devices at once;
  logging out on one device MUST NOT end the sessions on the others.
- **FR-012**: Every todo created after this feature MUST belong to exactly one user. Todos
  from before it belong to no one until they are claimed (FR-017), and no user can see them
  until then. Users MUST only be able to list, view, change and delete their own todos.
- **FR-013**: A request for another user's todo MUST be answered exactly like a request
  for a todo that does not exist.
- **FR-014**: The logged-in user's name MUST be shown in the app, next to the Log out
  control.
- **FR-015**: Validation problems and failures on the login and sign-up screens MUST be
  shown as short inline messages in plain language, without raw error codes.
- **FR-016**: The login and sign-up screens MUST follow the same accessibility and
  responsive rules as the rest of the web app (keyboard-only use, visible focus,
  accessible names, usable from 320 px wide).
- **FR-017**: Todos that existed before this feature MUST be kept and assigned to the first
  account whose sign-up completes. No existing todo is deleted. If sign-up is interrupted
  after the account is saved but before the todos are assigned, they go to the next account
  that signs up.

### Key Entities

- **User**: A person with a PyTodo account. Attributes: identifier, name, email (unique,
  case-insensitive), protected password, creation time. A user owns zero or more todos.
- **Session**: Proof that a user has logged in. Belongs to one user, has a creation time
  and a last-used time, expires 7 days after it was last used, and ends when the user
  logs out.
- **Todo** (existing): gains an owner, the user it belongs to.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A returning user can go from opening the app to seeing their todo list in
  under 15 seconds.
- **SC-002**: A new user can create an account and reach their (empty) todo list in under
  1 minute.
- **SC-003**: In testing, 0 todos are ever shown to or changed by a user who does not own
  them.
- **SC-004**: 100% of requests for todo data made without a valid session are refused.
- **SC-005**: No password appears in readable form in stored data, logs or responses.
- **SC-006**: Login and sign-up show their result within 2 seconds.
- **SC-007**: At least 9 of 10 first-time users complete sign-up on the first attempt
  without help.

## Assumptions

- Sign-up is part of this feature: "email must be unique" implies people create their own
  accounts, and a user's name is collected at sign-up.
- Users can only reach their own data; there are no admin or other roles.
- Out of scope for this phase: password reset ("forgot password"), email verification,
  changing name/email/password, deleting an account, "remember me" choices, social or
  single sign-on, two-factor authentication, and sharing todos between users.
- Repeated failed logins are not limited or locked in this phase.
- The login and sign-up screens are part of the existing PyTodo web app and use its
  existing look and components.
- English-only interface text, consistent with the rest of the app.
