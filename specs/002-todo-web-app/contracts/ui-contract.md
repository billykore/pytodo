# UI Contract: PyTodo Web App

The web app exposes one screen at `/`. This contract fixes the elements, accessible names,
keyboard behaviour and user-facing text that tests (and users) rely on. Visual tokens are in
[../research.md §8](../research.md#8-styling-and-visual-system).

**Backend contract**: unchanged — the five operations in
[../../001-todo-crud/contracts/openapi.yaml](../../001-todo-crud/contracts/openapi.yaml).
**New backend behaviour**: `GET /` (and built assets under `/assets/…`) return the web app
when it has been built; all existing paths respond exactly as before.

## Screen layout (top to bottom, single centered column ≤ 640 px)

1. Heading `h1` "PyTodo".
2. **New todo form** — text input + Add button.
3. **Filter bar** — remaining count + three filter buttons.
4. **Todo list** — `ul` of todo rows, or an empty state, or loading / load-error state.

## Elements and accessible names

| Element | Role / name | Behaviour |
|---------|-------------|-----------|
| New todo input | `textbox` "New todo" (placeholder "What needs to be done?") | autofocus on load; Enter submits; `maxlength` not set (so over-length shows the message rather than silently truncating) |
| Add button | `button` "Add" | submits; disabled while saving |
| Form message | `role="alert"` under the input | "Please enter a title." / "Title can be at most 200 characters." / "Couldn't save — please try again." |
| Remaining count | text, `aria-live="polite"` | "N items left" (singular "1 item left") |
| Filter buttons | `button` "All", "Active", "Completed" in a `group` "Filter todos" | selected one has `aria-pressed="true"` and accent styling |
| Todo row | `listitem` | shows title, description (if any, muted), created time "7 Dec 2026, 16:30 WIB" |
| Complete toggle | `checkbox` named by the todo title, e.g. "Buy milk"; `aria-describedby` → the row's created-time element | Space toggles; checked = completed |
| Edit button | `button` "Edit “Buy milk”" | enters edit mode; clicking the title also enters edit mode |
| Edit title | `textbox` "Title" | Enter saves, Escape cancels; focused on entering edit mode |
| Edit description | `textbox` (multi-line) "Description" | Escape cancels; Ctrl/Cmd+Enter saves |
| Save / Cancel | `button` "Save", `button` "Cancel" | Save disabled while saving |
| Delete button | `button` "Delete “Buy milk”" | replaces itself with the confirmation |
| Delete confirmation | text "Delete?" + `button` "Yes, delete" + `button` "No" | focus moves to "No"; Escape = No; after a successful delete, focus moves to the New todo input |
| Row message | `role="alert"` inside the row | "Couldn't save — please try again." / validation text |
| List notice | `role="alert"` above the list | "This todo no longer exists." (its row is removed) |

Titles may repeat, so row controls (checkbox, Edit, Delete) all carry `aria-describedby` pointing
to the row's created time; screen readers then announce e.g. "Buy milk, checkbox, 7 Dec 2026,
16:30 WIB". Tests use unique titles so role+name queries stay unambiguous.

Every interactive element shows a 2 px accent focus ring on `:focus-visible`.

## States

| State | What the user sees |
|-------|--------------------|
| Loading list | "Loading…" in place of the list (controls in form still usable once loaded) |
| Load failed | "Couldn't load your todos." + `button` "Try again" |
| Empty, filter All | "Nothing to do yet — add your first todo." |
| Empty, filter Active | "No active todos." |
| Empty, filter Completed | "No completed todos yet." |
| Completed row | checkbox checked, title struck through and muted |
| Row saving | row controls disabled, subtle reduced opacity |

## Responsiveness

- ≥ 320 px: everything fits; row actions (Edit, Delete) wrap under the title on narrow
  screens instead of overflowing.
- Long titles/descriptions wrap (`overflow-wrap: anywhere`); controls never overlap text.
- Touch targets ≥ 40 × 40 px.
