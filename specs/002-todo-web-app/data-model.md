# Data Model: PyTodo Web App

No new stored data. The web app reads and writes the **Todo** defined in
[../001-todo-crud/data-model.md](../001-todo-crud/data-model.md) through the existing HTTP API.
Everything below the first section is browser-only, in-memory state that resets on reload.

## Todo (from API, unchanged)

| Field | Type | Rules (enforced by server; mirrored in browser for instant feedback) |
|-------|------|----------------------------------------------------------------------|
| `id` | integer | assigned by server |
| `title` | string | trimmed, 1–200 chars |
| `description` | string \| null | ≤ 2,000 chars; the UI sends `null` when the field is left empty |
| `completed` | boolean | defaults to `false` |
| `created_at` | ISO-8601 with `+07:00` | shown as "7 Dec 2026, 16:30 WIB" |
| `updated_at` | ISO-8601 with `+07:00` | not shown in the list |

List order: as returned by `GET /todos` (newest first). New todos are prepended locally after
`201` so order is preserved without a refetch.

## View state (held in `App`)

| State | Type | Initial | Notes |
|-------|------|---------|-------|
| `todos` | `Todo[]` | `[]` | replaced by `GET /todos`; patched in place from each successful response |
| `status` | `'loading' \| 'ready' \| 'error'` | `'loading'` | initial list load; `error` shows a retry button |
| `filter` | `'all' \| 'active' \| 'completed'` | `'all'` | not persisted (spec: resets on load) |
| `pendingIds` | `Set<number>` | empty | rows with a request in flight → controls disabled (FR-016) |
| `rowErrors` | `Map<number, string>` | empty | inline message per row |
| `notice` | `string \| null` | `null` | list-level message for a row that was removed (404) |

Per-component local state:

| Component | State | Notes |
|-----------|-------|-------|
| `NewTodoForm` | `draft`, `error`, `saving` | draft kept on failure; cleared and refocused on success |
| `TodoItem` | `editing`, `editTitle`, `editDescription`, `confirmingDelete` | cancel restores from the `todo` prop |

## Derived values (computed on render, never stored)

- `visibleTodos = todos.filter(t => filter === 'all' || (filter === 'active') !== t.completed)`
- `remaining = todos.filter(t => !t.completed).length` → "3 items left" / "1 item left"

## State transitions per action

| Action | Request | On success | On 422 | On 404 | On network/5xx |
|--------|---------|------------|--------|--------|----------------|
| Add | `POST /todos {title}` | prepend; clear + focus input | inline field message, keep draft | — | "Couldn't save — please try again.", keep draft |
| Toggle | `PATCH /todos/{id} {completed}` | replace row | row message | remove row, "This todo no longer exists." | row message; checkbox stays at saved value |
| Edit | `PATCH /todos/{id} {title, description}` | replace row; leave edit mode | inline message, stay in edit mode | remove row + message | message, stay in edit mode |
| Delete | `DELETE /todos/{id}` | remove row | — | remove row + list notice | row message, row stays |
| Load | `GET /todos` | `status='ready'` | — | — | `status='error'` + Retry |
