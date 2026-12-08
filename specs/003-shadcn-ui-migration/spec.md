# Feature Specification: Migrate the Web App to the shadcn/ui Design System

**Feature Branch**: `003-shadcn-ui-migration`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Migrate the web app to shadcn/ui"

## Context

The PyTodo web app (feature 002, `specs/002-todo-web-app/`) was built with its own
hand-written styles and controls. Constitution v1.2.0, Principle V, now requires that the web UI
be built from the project's standard design system, shadcn/ui. This feature
brings the existing app into line. It is a **visual and structural migration only**: what users
can do, and how the app responds, stays exactly as feature 002 specified.

Naming the design system here is unavoidable, because adopting it is the purpose of the feature.
Every other requirement below is stated as user-visible behavior.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Everything I could do before still works the same way (Priority: P1)

A person who already uses PyTodo opens the app after the change. They add, complete, edit,
delete and filter todos exactly as before. The same keys, messages, confirmation step, loading
and error states and focus movement all behave the same.

**Why this priority**: A redesign that breaks a working todo list is worse than no redesign.
Keeping behavior the same is the minimum that makes this change shippable.

**Independent Test**: Run every acceptance scenario of feature 002, User Stories 1–5, against
the migrated app. All of them pass without changing what they expect.

**Acceptance Scenarios**:

1. **Given** the migrated app with an empty list, **When** the user types a title and presses
   Enter, **Then** the todo appears at the top, the input clears and keeps focus, as in 002 US1.
2. **Given** a todo in the list, **When** the user ticks its checkbox, **Then** it shows as
   completed only after the save succeeds, and the "items left" count updates, as in 002 US2.
3. **Given** a todo, **When** the user edits it and presses Escape, **Then** nothing changes
   and focus returns to its Edit button, as in 002 US3.
4. **Given** a todo, **When** the user chooses Delete, **Then** an inline confirmation appears in
   that row with focus on "No", and the todo is removed only after "Yes, delete", as in 002 US4.
5. **Given** a mixed list, **When** the user picks All, Active or Completed, **Then** the list
   and the selected-filter indication match 002 US5.
6. **Given** the server is unreachable, **When** the user tries to save a change, **Then** the
   same short message appears and the user's typed text is kept.

---

### User Story 2 - The app looks consistent and polished (Priority: P2)

The user sees one coherent visual style. Buttons, text fields, checkboxes, filter toggles and
messages all share the same shapes, spacing, type and colors. The app still looks minimalist,
light and uncluttered. Color still means the same thing: the accent color marks the main action,
focus and selected or checked state, and red appears only when confirming a delete.

**Why this priority**: Consistency is the visible benefit of adopting a shared design system.
It matters only once US1 holds.

**Independent Test**: Review every screen state, including empty, loading, load error, list,
editing, confirming delete, row error and notice. Every control and message belongs to the
shared style, and the color meanings above hold.

**Acceptance Scenarios**:

1. **Given** any screen state, **When** a reviewer inspects the controls, **Then** every button,
   field, checkbox, toggle and message comes from the shared design system. None is a one-off look.
2. **Given** any screen state other than a delete confirmation, **When** a reviewer checks the
   colors, **Then** no red appears.
3. **Given** the shared theme, **When** a maintainer changes the accent color in its single
   definition, **Then** every accent-colored element in the app changes with it.

---

### User Story 3 - The app stays accessible (Priority: P3)

A keyboard-only or screen-reader user can still do everything. Every control has a visible
focus indicator and a meaningful name, and text stays readable.

**Why this priority**: Feature 002 already met these standards. This story protects them from
regressing during the restyle. US1 covers the most important parts, and this story adds checks
specific to the restyle.

**Independent Test**: Complete add, complete, edit, delete and filter using only the keyboard,
and with a screen reader. Run an automated contrast check on the theme colors.

**Acceptance Scenarios**:

1. **Given** keyboard-only use, **When** the user tabs through the page, **Then** every control
   shows a clearly visible focus indicator, in the same order as before.
2. **Given** two todos with the same title, **When** a screen reader announces their checkboxes
   and buttons, **Then** each is told apart by its creation time, as in feature 002.
3. **Given** the theme colors, **When** the automated contrast check runs, **Then** all text and
   control borders meet WCAG 2.1 AA.

---

### Edge Cases

- Very long titles and descriptions still wrap inside the row, with no horizontal scrolling.
- A row that is saving still looks visibly busy, and its controls look disabled.
- At 320 px wide, the checkbox stays beside the title and the row actions move below it, as in
  feature 002.
- At 200% browser zoom, nothing overlaps or is cut off.
- Any motion the design system adds, such as transitions, MUST respect the user's reduced-motion
  setting.
- With 1,000 or more todos, the list still renders as fast as feature 002 required.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The app MUST keep every behavior defined in feature 002, FR-001 to FR-016: the same
  limits, message wording, keyboard shortcuts, confirmation step, loading and saving indicators,
  focus movement and time display.
- **FR-002**: Every interactive control and message area MUST use the project's standard design
  system (Constitution Principle V), with no hand-made equivalent. This covers buttons, single-line
  and multi-line text fields, checkboxes, filter toggles, inline messages, the list notice, the
  delete confirmation, and the loading and load-error states.
- **FR-003**: Colors, corner radius and other visual values MUST come from one shared theme,
  defined once. No screen or component may use a color value of its own.
- **FR-004**: Color meaning MUST stay as feature 002 FR-012 defines it. The accent color is for
  the primary action, focus and selected or checked state. Red is used only for confirming a delete.
- **FR-005**: Theme colors MUST meet WCAG 2.1 AA: 4.5:1 for text, and 3:1 for control borders and
  focus indicators. An automated check MUST verify this against the shared theme.
- **FR-006**: Every interactive control MUST show a visible focus indicator when reached by keyboard.
- **FR-007**: Row controls, meaning the completion checkbox and the row action buttons, MUST keep
  a hit area of at least 40 × 40 px.
- **FR-008**: The layout MUST work from 320 px to desktop widths with no horizontal scrolling. It
  MUST keep feature 002's narrow-screen row arrangement.
- **FR-009**: The app MUST keep a light, minimalist look: one centered column, generous spacing
  and few visual elements. A dark theme is out of scope.
- **FR-010**: The delete confirmation MUST stay inline in the todo's row, not a pop-up dialog. It
  MUST keep its focus behavior: focus moves to "No", Escape cancels, and focus returns to Delete.
- **FR-011**: The app MUST NOT change the server interface, stored data, or the address where it
  is served.
- **FR-012**: The existing automated checks of user-visible behavior MUST keep passing. Their
  expectations MUST NOT be weakened. Only references to page structure may be updated.

### Key Entities

No new data. The Todo entity and its fields are unchanged from feature 002.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of feature 002's acceptance scenarios, User Stories 1–5, pass on the migrated
  app.
- **SC-002**: Zero hand-made controls remain. Every control on every screen state is a design
  system component.
- **SC-003**: 100% of theme text and control colors pass WCAG 2.1 AA, and zero color values are
  defined outside the shared theme.
- **SC-004**: Changing the accent color in its single definition changes 100% of accent-colored
  elements, with no other edits.
- **SC-005**: With 1,000 todos, the list is visible and usable within 2 seconds of opening the
  app, as in feature 002 SC-003.
- **SC-006**: The app is fully usable at 320 px, 768 px and 1,440 px widths with no horizontal
  scrolling.
- **SC-007**: A keyboard-only user completes add, complete, edit, delete and filter with a
  visible focus indicator at every step.

## Assumptions

- Feature 002 is complete and is the baseline for behavior. This feature changes how the app
  looks and is built, not what it does.
- The current accent blue and danger red map onto the design system's "primary" and
  "destructive" roles. Small shade adjustments are acceptable if contrast still passes.
- Text labels on row actions ("Edit", "Delete") stay. Replacing them with icons only is out of
  scope.
- Light theme only. Dark mode, a theme switcher and new features are out of scope.
- The app is still built into the same location and served by the existing server, so no backend
  change is expected.
- The browsers supported are the same as feature 002 SC-006.
