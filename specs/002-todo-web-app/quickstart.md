# Quickstart: PyTodo Web App

Validation guide proving the feature works end to end. Element names and messages are defined
in [contracts/ui-contract.md](./contracts/ui-contract.md).

## Prerequisites

- Python 3.14 + `uv` (as for feature 001)
- Node `^22.22.2 || ^24.15.0 || >=26` with `npm` (jsdom 31 minimum)

## Setup

```bash
uv sync
cd frontend && npm install && cd ..
```

## Run automated checks

```bash
uv run pytest                      # backend, incl. static-mount integration test
cd frontend && npm test -- --run   # Vitest: components, api error mapping, contrast tokens
```

Expected: all tests pass.

## Run — development (hot reload)

```bash
uv run pytodo                      # API on http://127.0.0.1:8000
cd frontend && npm run dev         # UI on http://localhost:5173, /todos proxied to :8000
```

## Run — production-like (single server)

```bash
cd frontend && npm run build && cd ..   # writes src/pytodo/adapters/web/static/
uv run pytodo                           # UI at http://127.0.0.1:8000/, API docs at /docs
```

## Manual validation (maps to spec stories and success criteria)

| # | Do | Expect |
|---|----|--------|
| 1 | Open `/` with an empty database | "Nothing to do yet…" shown; cursor already in "New todo" (US1, SC-001) |
| 2 | Type "Buy milk", Enter; then "Call mom", Enter | Both appear, "Call mom" on top; input cleared and focused; "2 items left" (US1) |
| 3 | Press Enter with an empty input; paste 201 characters and press Enter | "Please enter a title." / "Title can be at most 200 characters."; nothing added |
| 4 | Reload | Same two todos, newest first (SC-007) |
| 5 | Tick "Buy milk" | Struck through + muted, "1 item left"; still ticked after reload (US2) |
| 6 | Click "Call mom" title, change to "Call mum", add a description, Enter | Updated title, description shown smaller beneath (US3) |
| 7 | Start editing, then press Escape | Original values restored |
| 8 | Delete "Call mum" → "No"; then Delete → "Yes, delete" | First keeps it; second removes it (US4) |
| 9 | Click Active / Completed / All | Correct subsets; filter-specific empty messages (US5) |
| 10 | Stop the API (`Ctrl+C`), try to add a todo | "Couldn't save — please try again."; typed text kept |
| 11 | Delete a todo via `/docs`, then tick it in the UI without reloading | "This todo no longer exists."; row removed |
| 12 | Unplug the mouse: do steps 2, 5, 6, 8, 9 with Tab / Shift+Tab / Space / Enter / Escape only | All possible; focus ring always visible (SC-005) |
| 13 | Browser dev tools responsive mode at 320, 768, 1440 px | No horizontal scroll or overlap (SC-006) |
| 14 | Create ~1,000 todos via the API, reload | List interactive within 2 s (SC-003) |
