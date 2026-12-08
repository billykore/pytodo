# Tasks: PyTodo Web App

**Input**: Design documents from `/specs/002-todo-web-app/`
(plan.md, spec.md, research.md, data-model.md, contracts/ui-contract.md, quickstart.md)

**Tests**: Mandatory per story (Constitution IV). Frontend tests stub `fetch`; no real server.
Write each story's tests first and see them fail.

## Format: `- [ ] ID [P?] [Story?] Description with file path`

- **[P]**: different files, no dependency on an unfinished task
- Exact accessible names and user-facing text: `specs/002-todo-web-app/contracts/ui-contract.md`
- Do **not** change the API, `src/pytodo/domain/` or `src/pytodo/application/`

---

## Phase 1: Setup

- [X] T001 Create `frontend/package.json` (`"type": "module"`, scripts `dev`: `vite`, `build`: `vite build`, `test`: `vitest`; deps `react@^19.3`, `react-dom@^19.3`; devDeps `vite@^8.4`, `@vitejs/plugin-react@^6.3`, `vitest@^5.1`, `@testing-library/react@^16.3`, `@testing-library/dom`, `@testing-library/user-event@^14.6`, `@testing-library/jest-dom@^8`, `jsdom@^31`), then run `npm install` in `frontend/` and keep `frontend/package-lock.json`
- [X] T002 [P] Add `frontend/node_modules/` and `src/pytodo/adapters/web/static/` to `.gitignore`
- [X] T003 Create `frontend/vite.config.js` (react plugin; `server.proxy` `/todos` → `http://127.0.0.1:8000`; `build.outDir` `../src/pytodo/adapters/web/static` with `emptyOutDir: true`; `test.environment` `jsdom`, `test.setupFiles` `./src/test/setup.js`)
- [X] T004 [P] Create `frontend/index.html` (`lang="en"`, viewport meta, title "PyTodo", `#root`, script `/src/main.jsx`) and `frontend/src/main.jsx` (imports `./styles.css`, renders `<App />` in StrictMode)

---

## Phase 2: Foundational (blocks all stories)

- [X] T005 [P] Create `frontend/src/test/setup.js`: import `@testing-library/jest-dom/vitest`, run RTL `cleanup` and `vi.unstubAllGlobals` after each test, and export a `stubFetch(...responses)` helper that stubs global `fetch` with queued `{status, body}` responses or a network rejection and records calls
- [X] T006 [P] Write `frontend/src/test/api.test.js`: each of list/create/update/delete sends the right method, URL and JSON body; delete handles `204` with no body; 422 title `string_too_short` → "Please enter a title."; 422 title `string_too_long` → "Title can be at most 200 characters."; 422 description `string_too_long` → "Description can be at most 2000 characters."; any other 422 (e.g. `type: "value_error"` from domain validation) → per-field fallback "Please check the title." / "Please check the description."; 404 → "This todo no longer exists."; 500 and network failure → "Couldn't save — please try again."
- [X] T007 Implement `frontend/src/api.js`: `listTodos()`, `createTodo(title)`, `updateTodo(id, patch)`, `deleteTodo(id)` using native `fetch` on relative `/todos` URLs; every failure throws `ApiError {status, message}` with the messages in T006 (`status` 0 for network errors; map 422 by `detail[0].loc` field and `type`, falling back to the per-field generic message for any unknown type; never expose raw server text); JSDoc on exports
- [X] T008 [P] Create `frontend/src/styles.css`: `:root` tokens `--bg --surface --text --muted --accent --danger --control-border --divider` with the values in research.md §8; system font; centered column `max-width: 640px`; 2px accent `:focus-visible` ring; controls ≥ 40×40px; `overflow-wrap: anywhere` for todo text; no horizontal scroll at 320px
- [X] T009 [P] Write `frontend/src/test/contrast.test.js`: read `src/styles.css`, parse the `:root` hex tokens, assert WCAG ratio ≥ 4.5 for text/muted/accent/danger on surface, text/muted/accent on bg and `#FFFFFF` on accent, and ≥ 3 for control-border on surface
- [X] T010 [P] Write `tests/integration/test_web_app.py`: with a temp `web_dir` containing `index.html`, `create_app(database_url=<tmp sqlite>, web_dir=tmp)` serves it at `GET /`, `GET /todos` and `/openapi.json` still work and `/openapi.json` has no `/` path; with a non-existent `web_dir`, `GET /` is 404 and `/todos` works
- [X] T011 In `src/pytodo/app.py` add `web_dir: Path | None = None` to `create_app` (default `Path(__file__).parent / "adapters" / "web" / "static"`); after `include_router`, if the directory exists mount `StaticFiles(directory=web_dir, html=True)` at `/`; update the docstring; `uv run pytest` and `uv run ruff check` pass

**Checkpoint**: `api.js`, tokens and static serving work.

---

## Phase 3: User Story 1 - Add and see todos (P1) 🎯 MVP

**Goal**: Open the app, see todos newest first, add one with Enter or Add.

**Independent Test**: Empty list → add three → newest first → reload → still there.

- [X] T012 [US1] Write `frontend/src/test/App.test.jsx` (use unique titles in every fixture) with US1 cases: "Loading…"; empty state "Nothing to do yet — add your first todo."; input focused; Enter and Add both prepend, clear and refocus; blank and 201-character titles show the form message and send no request; failed POST keeps the typed text; double submit sends one POST; load failure shows "Couldn't load your todos." and "Try again" recovers; row shows title, description and "7 Dec 2026, 16:30 WIB" for `2026-12-07T16:30:00+07:00`
- [X] T013 [P] [US1] Create `frontend/src/format.js` with `formatTime(iso)` using `Intl.DateTimeFormat('en-GB', {timeZone: 'Asia/Jakarta', dateStyle: 'medium', timeStyle: 'short'})` plus " WIB"
- [X] T014 [P] [US1] Create `frontend/src/components/NewTodoForm.jsx` (props `onAdd(title)`, `disabled`): textbox "New todo" with placeholder "What needs to be done?", button "Add", no `maxlength`; trim and validate 1–200 before calling; `role="alert"` message; keep the draft on failure; clear on success; while saving disable only the button and ignore resubmits (keeps focus); focus the input whenever `disabled` becomes false
- [X] T015 [P] [US1] Create `frontend/src/components/TodoItem.jsx` rendering an `li` with title, optional muted description and `formatTime(todo.created_at)` in an element with a per-row `id` (e.g. `todo-<id>-time`); every row control added later sets `aria-describedby` to it
- [X] T016 [US1] Create `frontend/src/App.jsx`: `h1` "PyTodo"; state `todos` and `status` (`loading|ready|error`); load with `listTodos()` and a "Try again" button; `NewTodoForm` disabled until `ready`; prepend the created todo; `ul` of `TodoItem` or the empty state. Also add the shared row-action plumbing later stories use: state `pendingIds`, `rowErrors`, `notice`; `onUpdate(id, patch)` that ignores the call if the row is pending, replaces the row only from the server response, on 404 removes the row and sets `notice` (rendered with `role="alert"` above the list, cleared on the next action), on other errors sets the row error, and returns `true`/`false`; pass `todo`, `pending`, `error`, `onUpdate` to `TodoItem`
- [X] T017 [US1] Add layout styles for the form, list, rows, loading, error and empty states to `frontend/src/styles.css`; `npm test -- --run` passes

**Checkpoint**: MVP — usable via `npm run dev` or `npm run build` + `uv run pytodo`.

---

## Phase 4: User Story 2 - Mark done or not done (P2)

**Goal**: Tick and untick todos; see how many are left.

**Independent Test**: Tick a todo, reload, still ticked; untick; count follows.

- [X] T018 [US2] Add US2 cases to `frontend/src/test/App.test.jsx`: checkbox named by the title toggles via `PATCH {completed}`; checkbox disabled while pending; failure keeps the saved value and shows a row alert; 404 removes the row and shows "This todo no longer exists." above the list; count reads "1 item left" / "2 items left" and updates
- [X] T019 [P] [US2] Add `itemsLeft(n)` to `frontend/src/format.js`
- [X] T020 [P] [US2] Create `frontend/src/components/FilterBar.jsx` showing `itemsLeft(remaining)` with `aria-live="polite"`
- [X] T021 [US2] In `frontend/src/App.jsx` compute `remaining` and render `FilterBar` above the list
- [X] T022 [US2] In `frontend/src/components/TodoItem.jsx` add the checkbox (`aria-label={todo.title}`, `aria-describedby` the row time, disabled when `pending`) and the row `role="alert"`; in `frontend/src/styles.css` style completed titles (line-through + muted), pending rows (reduced opacity) and the count

---

## Phase 5: User Story 3 - Edit a todo (P3)

**Goal**: Edit title and description inline, save or cancel.

**Independent Test**: Edit, save, reload, persisted; edit, cancel, unchanged.

- [X] T023 [US3] Write `frontend/src/test/TodoItem.test.jsx` with US3 cases (render `<App />` with stubbed fetch): Edit button and title click open edit mode with "Title" focused; Enter and "Save" send `PATCH {title, description}`; empty description sends `null`; Ctrl/Cmd+Enter saves from "Description"; Escape and "Cancel" restore; blank/over-length title or over-2000 description shows a message and sends nothing; failed save stays in edit mode with the text kept
- [X] T024 [US3] Add edit mode to `frontend/src/components/TodoItem.jsx`: button `Edit “<title>”`, textbox "Title", textarea "Description", "Save"/"Cancel", client validation, call `onUpdate` and leave edit mode only when it returns `true`; Save disabled when `pending`; return focus to the Edit button on close
- [X] T025 [US3] Style edit mode and row actions in `frontend/src/styles.css` (actions wrap below the title on narrow screens)

---

## Phase 6: User Story 4 - Delete a todo (P4)

**Goal**: Delete with an inline confirmation.

**Independent Test**: Add two, delete one, reload, only the other remains.

- [X] T026 [US4] Add US4 cases to `frontend/src/test/TodoItem.test.jsx`: `Delete “<title>”` shows "Delete?", "Yes, delete", "No" with focus on "No"; "No" and Escape send nothing; "Yes, delete" sends `DELETE` and removes the row; 404 removes the row and shows the notice; 500 keeps the row with an alert
- [X] T027 [US4] Add `onDelete(id)` to `frontend/src/App.jsx` using the same pending/error/notice handling as `onUpdate`; after removal move focus to the "New todo" input
- [X] T028 [US4] Add the delete button and inline confirmation to `frontend/src/components/TodoItem.jsx` and style it with `--danger` in `frontend/src/styles.css`

---

## Phase 7: User Story 5 - Filter the list (P5)

**Goal**: View All, Active or Completed.

**Independent Test**: Three todos, one completed; each filter shows the right set.

- [X] T029 [US5] Add US5 cases to `frontend/src/test/App.test.jsx`: "All" pressed by default; each filter shows its subset; completing under "Active" removes the row from view; empty messages "No active todos." and "No completed todos yet."; adding under "Completed" still adds (visible under "All")
- [X] T030 [US5] In `frontend/src/components/FilterBar.jsx` (create it if US2 is not done yet, without the count) add buttons "All", "Active", "Completed" (`aria-pressed`, inside `role="group"` named "Filter todos")
- [X] T031 [US5] In `frontend/src/App.jsx` add `filter` state, derive `visibleTodos` and pick the empty message per filter; style the buttons in `frontend/src/styles.css`

---

## Phase 8: Polish

- [X] T032 [P] Document setup, test, dev and build commands and the `/docs` link in `README.md`
- [X] T033 Run `uv run pytest`, `uv run ruff check`, `npm test -- --run` and `npm run build` in `frontend/`; fix failures and confirm `git status` shows no build output or `node_modules`
- [X] T034 Walk through all 14 steps of `specs/002-todo-web-app/quickstart.md` in a real browser (keyboard-only, 320/768/1440px, ~1,000 todos) against a temporary database via `PYTODO_DATABASE_URL`; fix what fails and report any step not run

---

## Dependencies & Execution Order

- Setup → Foundational → US1 → US2 → US3 → US4 → US5 → Polish
- US1 creates `App.jsx`, `TodoItem.jsx` and the shared `onUpdate`/pending/notice plumbing, so every later story depends only on US1
- US2–US5 do not depend on each other and can be built and tested in any order after US1
- They edit the same files (`App.jsx`, `TodoItem.jsx`, `styles.css`), so run them one at a time to avoid conflicts
- Within a story: tests first, then implementation

## Parallel Opportunities

- Setup: T002 with T001; T004 after T001
- Foundational: T005, T008, T010 together; then T006 and T009; T007 after T006; T011 after T010
- US1: T013, T014, T015 together (after T012)
- US2: T019, T020 together

## Implementation Strategy

1. **MVP**: Phases 1–3, then stop and try it in the browser.
2. Add US2, US3, US4, US5 one at a time; run `npm test -- --run` after each.
3. Finish with Polish.

---

## Phase 9: Convergence

- [X] T035 Stop using `--danger` red for non-destructive messages in `frontend/src/styles.css`: show `.message` text in `--text` (keep `role="alert"`, optionally prefix an inline "!" icon) and give `.notice` a neutral `--control-border` left border, so red appears only on the delete confirmation ("Delete?" label, "Yes, delete" button); keep `contrast.test.js` passing per FR-012 (contradicts)
- [X] T036 Give the completion checkbox a ≥ 40 × 40 px hit area in `frontend/src/components/TodoItem.jsx` and `frontend/src/styles.css` (e.g. wrap the 20 px input in a 40 × 40 `label` that keeps `aria-label`/`aria-describedby` on the input), with no visual size change, per ui-contract.md "Touch targets ≥ 40 × 40 px" (partial)
- [X] T037 Disable the `Edit “<title>”` button in `frontend/src/components/TodoItem.jsx` while the delete confirmation is open, so edit mode cannot start mid-confirmation and bring the confirmation back afterwards; add a case to `frontend/src/test/TodoItem.test.jsx` per US4/AC1–AC2 (partial)
- [X] T038 Align the design docs with the built and tested behaviour: in `specs/002-todo-web-app/data-model.md` set the Delete → On 404 cell to "remove row + list notice"; in `specs/002-todo-web-app/contracts/ui-contract.md` add "after a successful delete, focus moves to the New todo input" to the Delete confirmation row, per plan: data-model / ui-contract (partial)
