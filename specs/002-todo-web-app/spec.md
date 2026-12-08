# Feature Specification: PyTodo Web App

**Feature Branch**: `002-todo-web-app`

**Created**: 2026-12-07

**Status**: Draft

**Input**: User description: "Develop web app for PyTodo. The UI must be modern and easy to use todo list app. Use minimalist design and clear color"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add and see todos in the browser (Priority: P1)

The user opens PyTodo in a web browser and immediately sees their todo list. They type a
title into a single, always-visible input and press Enter (or an "Add" button); the new
todo appears at the top of the list without the page reloading.

**Why this priority**: Seeing and adding todos is the core of the app; with only this
story the user already has a usable browser-based todo list.

**Independent Test**: Open the app with an empty list, add three todos, and confirm they
appear newest first; reload the page and confirm they are still there.

**Acceptance Scenarios**:

1. **Given** an empty list, **When** the user opens the app, **Then** a friendly empty
   state is shown (e.g., "Nothing to do yet — add your first todo") and the input is
   focused and ready for typing.
2. **Given** the app is open, **When** the user types "Buy milk" and presses Enter,
   **Then** "Buy milk" appears at the top of the list as not completed, and the input is
   cleared and stays focused for the next entry.
3. **Given** existing todos, **When** the user reloads the page, **Then** the same todos
   are shown, newest first.
4. **Given** the app is open, **When** the user submits an empty or whitespace-only
   title, **Then** nothing is added and a short inline message says a title is required.
5. **Given** the app is open, **When** the user types a title longer than 200
   characters, **Then** the app shows the limit and does not add the todo.

---

### User Story 2 - Mark a todo done or not done (Priority: P2)

The user ticks a todo's checkbox to mark it completed, and unticks it to mark it not
completed. Completed todos are visibly distinct (e.g., muted and struck through) but stay
in the list.

**Why this priority**: Checking things off is the most frequent action after adding them.

**Independent Test**: Add a todo, tick it, confirm it looks completed, reload, confirm it
is still completed, then untick it.

**Acceptance Scenarios**:

1. **Given** a not-completed todo, **When** the user ticks it, **Then** it immediately
   shows as completed and stays completed after a reload.
2. **Given** a completed todo, **When** the user unticks it, **Then** it shows as not
   completed again.
3. **Given** the list, **When** any todo's status changes, **Then** the count of
   remaining (not completed) todos updates immediately.

---

### User Story 3 - Edit a todo (Priority: P3)

The user changes a todo's title or adds/changes its description directly in the list
(e.g., by clicking the title or an edit control), then saves or cancels.

**Why this priority**: Fixing typos and adding detail matters, but the list is useful
without it.

**Independent Test**: Add a todo, edit its title and description, save, reload, and
confirm the changes persisted; start another edit and cancel, confirming nothing changed.

**Acceptance Scenarios**:

1. **Given** a todo titled "Buy milk", **When** the user edits the title to "Buy oat milk"
   and saves (Enter or a Save control), **Then** the list shows "Buy oat milk".
2. **Given** a todo being edited, **When** the user cancels (Escape or a Cancel control),
   **Then** the todo returns to its previous values.
3. **Given** a todo being edited, **When** the user clears the title and tries to save,
   **Then** the save is refused with an inline message and the original title is kept.
4. **Given** a todo with a description, **When** the user views the list, **Then** the
   description is shown beneath the title in a smaller, secondary style.

---

### User Story 4 - Delete a todo (Priority: P4)

The user removes a todo they no longer need.

**Why this priority**: Keeps the list tidy; completing a todo is an acceptable substitute
until this exists.

**Independent Test**: Add two todos, delete one, confirm the deletion, and check only the
other remains after a reload.

**Acceptance Scenarios**:

1. **Given** a todo, **When** the user chooses to delete it, **Then** the app asks for a
   quick confirmation, because deletion is permanent.
2. **Given** the confirmation is shown, **When** the user confirms, **Then** the todo
   disappears from the list; **When** the user cancels, **Then** the todo stays.

---

### User Story 5 - Filter the list (Priority: P5)

The user switches between viewing All, Active (not completed), and Completed todos.

**Why this priority**: Helpful once the list grows, but not needed for basic use.

**Independent Test**: Add three todos, complete one, and confirm each filter shows the
right subset; the "All" view is the default when opening the app.

**Acceptance Scenarios**:

1. **Given** two active and one completed todo, **When** the user selects "Active",
   **Then** only the two active todos are shown.
2. **Given** the "Completed" filter is selected and none are completed, **Then** an empty
   state specific to that filter is shown (e.g., "No completed todos yet").
3. **Given** the "Active" filter is selected, **When** the user completes a todo, **Then**
   it leaves the visible list.

---

### Edge Cases

- **Service unavailable or request fails**: the app shows a clear, non-technical message
  (e.g., "Couldn't save — please try again"), keeps the user's typed text, and the list
  never shows a change that was not actually saved.
- **Todo deleted elsewhere** (e.g., in another tab): acting on it shows "This todo no
  longer exists" and removes it from the view.
- **Very long title or description** (up to the 200/2,000-character limits): text wraps
  and never breaks the layout or overlaps controls.
- **Many todos** (up to ~1,000): the list remains scrollable and responsive.
- **Leading/trailing spaces** in a title are trimmed; duplicate titles are allowed.
- **Rapid repeated clicks** on Add or a checkbox do not create duplicates or leave the
  todo in an inconsistent state.
- **Small screens** (down to 320 px wide): all actions remain reachable without
  horizontal scrolling.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The app MUST be reachable in a web browser and show the todo list as the
  first and only main screen, with no sign-in.
- **FR-002**: Users MUST be able to add a todo by entering a title (1–200 characters
  after trimming) and submitting with Enter or an Add control; an optional description
  (up to 2,000 characters) MAY be added when editing.
- **FR-003**: The list MUST show each todo's title, description (if any), completed
  status, and creation time, newest first.
- **FR-004**: Users MUST be able to mark a todo completed or not completed with a single
  click or key press.
- **FR-005**: Users MUST be able to edit a todo's title and description inline, with save
  and cancel, applying the same limits as FR-002.
- **FR-006**: Users MUST be able to delete a todo after a confirmation step.
- **FR-007**: Users MUST be able to filter the list by All, Active, and Completed, and
  see a count of remaining (not completed) todos.
- **FR-008**: Every change (add, complete, edit, delete) MUST be saved through PyTodo's
  existing todo service so the data matches what any other client sees and persists
  across reloads and restarts.
- **FR-009**: Changes MUST appear on screen without a full page reload.
- **FR-010**: Validation problems and failures MUST be shown as short inline messages next
  to the affected control, in plain language; the app MUST NOT show raw error codes or
  technical details.
- **FR-011**: Times shown MUST be in Asia/Jakarta time (WIB, UTC+07:00), consistent with
  feature 001, in a short human-friendly format.
- **FR-012**: Visual design MUST be minimalist: a light, uncluttered layout centered on a
  single list column, one accent color used only for interactive emphasis (primary action,
  focus, selected or checked state), a red reserved for destructive confirmation, plenty
  of whitespace, and no decorative elements that do not serve a task.
- **FR-013**: Colors MUST be clear and readable: text and essential controls MUST meet
  WCAG 2.1 AA contrast (4.5:1 for body text, 3:1 for large text and UI components), and
  completed/active state MUST NOT be conveyed by color alone.
- **FR-014**: All actions MUST be usable with keyboard only, with a visible focus
  indicator, and all controls MUST have accessible names for screen readers.
- **FR-015**: The layout MUST adapt to screens from 320 px wide (phone) to desktop
  without horizontal scrolling or overlapping elements.
- **FR-016**: The app MUST indicate when it is loading the list or saving a change, and
  prevent duplicate submissions while a save is in progress.

### Key Entities

- **Todo**: The existing PyTodo item (identifier, title, optional description, completed
  status, creation time, last-updated time). The web app displays and changes todos; it
  introduces no new stored data.
- **Filter**: The user's current view choice (All, Active, Completed). Not stored; resets
  to All on page load.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user can add their first todo within 10 seconds of the page
  appearing, with no instructions.
- **SC-002**: In a usability check, at least 9 of 10 users complete add, complete, edit,
  and delete tasks on the first attempt without help.
- **SC-003**: The list is visible and interactive within 2 seconds of opening the app, for
  lists of up to 1,000 todos.
- **SC-004**: Adding, completing, or deleting a todo shows its result on screen within
  1 second.
- **SC-005**: 100% of text and controls pass WCAG 2.1 AA contrast checks, and every
  action can be completed by keyboard alone.
- **SC-006**: The app is fully usable at 320 px, 768 px, and 1,440 px widths in current
  versions of major browsers (Chrome, Firefox, Safari, Edge).
- **SC-007**: After any change and a page reload, the list matches what was saved in
  100% of cases.

## Assumptions

- The web app is a front end for the todo capabilities delivered in feature 001
  (create, list, view, update, delete); those capabilities and their validation rules
  are reused, not redefined.
- Single user, no sign-in, as in feature 001. Accounts, sharing, and sync between users
  are out of scope.
- The web app is served by the same PyTodo application, so no separate hosting or
  cross-site setup is required.
- Light theme only; dark mode is out of scope for this phase.
- Deletion is permanent (no undo or trash), so a confirmation step is used instead.
- Out of scope: due dates, priorities, tags, search, drag-to-reorder, bulk actions
  (e.g., "clear completed"), offline use, and installable/mobile-app packaging.
- Filter choice is not remembered between visits.
- English-only interface text.
