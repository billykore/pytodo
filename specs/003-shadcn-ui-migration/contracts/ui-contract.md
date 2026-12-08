# UI Contract: shadcn/ui Migration

**Baseline**: [../../002-todo-web-app/contracts/ui-contract.md](../../002-todo-web-app/contracts/ui-contract.md)
still applies in full. That covers every accessible name, role, piece of wording, keyboard
behavior, focus move and state in it. This file lists only what the migration adds or changes.
If the two files conflict, the baseline wins, except on the points listed under "Changed".

**Backend contract**: unchanged. `GET /` still serves the built app.

## Element → component

| Element (baseline) | Component | Variant / size |
|--------------------|-----------|----------------|
| New todo input | `Input` | — |
| Add button | `Button` | `default` (primary) |
| Form message | `Alert` | default variant |
| Remaining count | plain text (`text-muted-foreground`, `aria-live="polite"`) | — |
| Filter buttons + group | `Button` ×3 with `aria-pressed` in `div role="group"` (research §8 outcome) | selected `default` (primary), others `ghost` |
| Todo list surface | `Card` containing the `ul` | — |
| Complete toggle | `Checkbox` inside a 40×40 `<label>` | — |
| Edit, Delete buttons | `Button` | `ghost`, `h-10` (40 px) |
| Edit title, description | `Input`, `Textarea` with `Label` (`sr-only`) | — |
| Save / Cancel | `Button` | `default` / `ghost` |
| Delete confirmation | text "Delete?" (`text-destructive`) + `Button` "Yes, delete" + `Button` "No" | `destructive` / `outline` |
| Row message, list notice | `Alert` | default variant; never `destructive` |
| Loading, load failed, empty states | `Empty` (+ `Button` "Try again") | — |

## Unchanged (must still hold)

- All accessible names and roles: textbox "New todo", button "Add", checkbox named by the
  title, button `Edit “…”` / `Delete “…”`, group "Filter todos" with `aria-pressed` items, and
  `role="alert"` messages.
- All user-facing text, word for word.
- `aria-describedby` from the checkbox, Edit and Delete to the row's time element.
- The focus moves:
  - on load, focus is on New todo;
  - after an edit, focus returns to Edit;
  - when the confirmation opens, focus goes to No, and after it closes, back to Delete;
  - after a successful delete, focus goes to New todo.
- The keys: Enter, Escape, Ctrl/Cmd+Enter and Space.
- The 320 px row layout: the checkbox sits beside the title, and the actions wrap below.

## Changed

| Aspect | Baseline (002) | After migration |
|--------|----------------|-----------------|
| Checkbox element | native `<input type="checkbox">` | Base UI `<span role="checkbox">` plus a hidden input; disabled = `aria-disabled="true"` |
| Completed row hook | `.completed` class | `data-completed` attribute on the `li` |
| "Yes, delete" | solid red | 10% red tint with red text (shadcn base-nova destructive style) |
| Focus ring | 2 px accent outline | the shadcn ring in `--ring` at **full opacity**, at least 3:1 |
| Colors | 8 tokens in `styles.css` | shadcn theme variables in `index.css` (data-model.md, Theme) |
| Pointer cursor on buttons | pointer | pointer (initialized with `shadcn init --pointer`) |
