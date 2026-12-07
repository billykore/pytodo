# Feature Specification: Personal Todo List Management

**Feature Branch**: `001-todo-crud`

**Created**: 2026-12-06

**Status**: Draft

**Input**: User description: "PyTodo is a personal todo app list. User can create, delete, update, and see list of todo he/she made. No login for first phase"

## Clarifications

### Session 2026-12-06

- Q: Which time zone are todo times shown in? → A: Asia/Jakarta (WIB, UTC+07:00).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and view todos (Priority: P1)

The user adds a todo by giving it a title (and optionally a description), then sees it in
their todo list along with every other todo they have created.

**Why this priority**: Creating and seeing todos is the minimum that makes a todo list
useful; every other action depends on todos existing.

**Independent Test**: Create several todos, then view the list and confirm each appears
with the details entered and marked as not completed.

**Acceptance Scenarios**:

1. **Given** an empty todo list, **When** the user creates a todo titled "Buy milk",
   **Then** the list contains exactly one todo titled "Buy milk", marked not completed.
2. **Given** the user has created three todos, **When** the user views the list,
   **Then** all three todos are shown, newest first.
3. **Given** an empty todo list, **When** the user views the list, **Then** an empty list
   is shown without error.
4. **Given** any state, **When** the user tries to create a todo with an empty or
   whitespace-only title, **Then** the todo is rejected with a message explaining the title
   is required, and the list is unchanged.

---

### User Story 2 - Update a todo (Priority: P2)

The user changes an existing todo's title or description, or marks it as completed or not
completed.

**Why this priority**: Marking work done and correcting mistakes is the main ongoing use of
a todo list, but it requires todos to exist first.

**Independent Test**: Create a todo, update its title and mark it completed, then view it
and confirm the changes are shown.

**Acceptance Scenarios**:

1. **Given** a todo titled "Buy milk", **When** the user changes its title to "Buy oat
   milk", **Then** the list shows the todo with the new title.
2. **Given** a not-completed todo, **When** the user marks it completed, **Then** the todo
   is shown as completed; marking it not completed again reverts this.
3. **Given** an existing todo, **When** the user tries to set its title to empty,
   **Then** the update is rejected with a message and the todo is unchanged.
4. **Given** a todo that does not exist, **When** the user tries to update it,
   **Then** the user is told the todo was not found.

---

### User Story 3 - Delete a todo (Priority: P3)

The user removes a todo they no longer need from their list.

**Why this priority**: Keeps the list clean, but the list remains usable without it
(todos can be marked completed instead).

**Independent Test**: Create two todos, delete one, then view the list and confirm only the
other remains.

**Acceptance Scenarios**:

1. **Given** a list with todos "A" and "B", **When** the user deletes "A", **Then** the list
   contains only "B".
2. **Given** a todo that does not exist (or was already deleted), **When** the user tries
   to delete it, **Then** the user is told the todo was not found.

---

### Edge Cases

- Title longer than 200 characters: rejected with a message stating the limit.
- Description longer than 2,000 characters: rejected with a message stating the limit.
- Leading/trailing whitespace in the title is trimmed before saving.
- Duplicate titles are allowed; each todo is distinguished by its own identifier.
- Updating a todo with no changes leaves it as it was and does not fail.
- Viewing or acting on a single todo by an identifier that does not exist returns a
  "not found" result, never another todo.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Users MUST be able to create a todo with a required title (1–200 characters
  after trimming) and an optional description (up to 2,000 characters).
- **FR-002**: System MUST assign each todo a unique identifier, a not-completed status, and
  a creation time when it is created.
- **FR-003**: Users MUST be able to view the list of all their todos, ordered newest first,
  showing each todo's title, description, completed status, and creation time.
- **FR-004**: Users MUST be able to view a single todo by its identifier.
- **FR-005**: Users MUST be able to update a todo's title, description, and completed
  status, individually or together; the same validation as FR-001 applies.
- **FR-006**: System MUST record the time a todo was last updated.
- **FR-007**: Users MUST be able to delete a todo permanently.
- **FR-008**: System MUST reject invalid input with a message that names the field and the
  problem, leaving stored data unchanged.
- **FR-009**: System MUST report "not found" when a requested todo does not exist.
- **FR-010**: Todos MUST persist and remain available after the application restarts.
- **FR-011**: The application MUST be usable without signing in; in this phase all todos
  belong to a single user.
- **FR-012**: All creation and last-updated times shown to the user MUST be in the
  Asia/Jakarta time zone (WIB, UTC+07:00) and state that offset explicitly.

### Key Entities

- **Todo**: One item on the user's list. Attributes: unique identifier, title, optional
  description, completed status, creation time, last-updated time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can create a new todo in under 10 seconds from opening the app.
- **SC-002**: The todo list appears within 1 second for lists of up to 1,000 todos.
- **SC-003**: 100% of created, updated, and deleted todos are reflected correctly in the
  list immediately after the action and after an application restart.
- **SC-004**: Every invalid action (empty title, over-length text, missing todo) produces a
  clear message and causes no data change, in 100% of cases.

## Assumptions

- Single user per installation; no accounts, login, or sharing in this phase. Multi-user
  support and authentication are planned for a later phase.
- Deletion is permanent with no undo or trash.
- No due dates, priorities, tags, search, filtering, or sorting options beyond newest
  first in this phase.
- The full list is returned at once; personal use is expected to stay under ~1,000 todos.
- The user interacts through the application's programmatic interface; a graphical
  interface is out of scope for this phase.
- Times are always shown in Asia/Jakarta time regardless of where the application runs; a
  per-user time zone setting is out of scope for this phase.
