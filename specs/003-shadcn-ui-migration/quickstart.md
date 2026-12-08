# Quickstart: Validate the shadcn/ui Migration

## Prerequisites

- Node `^22.22.2 || ^24.15.0 || >=26`. The default `/usr/local/bin/node` (v22.13) is too old,
  so use Homebrew Node: `export PATH=/opt/homebrew/bin:$PATH`.
- `uv` for the backend.

## Automated checks

```bash
cd frontend
npm install
npm test -- --run      # all behavior tests from 002 + contrast.test.js + theme.test.js
npm run build          # output in ../src/pytodo/adapters/web/static/
cd ..
uv run pytest          # backend unchanged; test_web_app.py still serves the build at /
uv run ruff check
```

**Expected**:
- All the commands above pass.
- The behavior tests have the same count of `it` blocks as 002 or more. None is removed, and
  no expectation is loosened (FR-012).

## Structure checks

```bash
cd frontend
test -f components.json && grep -q '"tsx": false' components.json
ls src/components/ui/        # alert, button, card, checkbox, empty, input, label, textarea
test ! -e src/styles.css
grep -rn 'pytodo:' src/components/ui/   # every edit to a generated file is listed here
grep -rnE '<(button|input|textarea)\b' src/App.jsx src/components/*.jsx   # expect no output (SC-002)
```

The one native element allowed in feature components is the `<label>` that wraps the
checkbox.

## Manual walk-through

Run the app with `uv run pytodo` after building, or use `npm run dev` with the API on :8000.

1. **Baseline**: repeat all 14 steps of
   [../002-todo-web-app/quickstart.md](../002-todo-web-app/quickstart.md). Each result must
   match the step's expected result there (SC-001).
2. **Consistency (US2)**: step through these states:
   - empty, loading, load error;
   - a list with completed rows;
   - editing, confirming a delete;
   - a row error, the list notice.

   Every control should share one look, and red should appear only during "Delete?".
3. **Single theme (SC-004)**: in `src/index.css`, change `--primary` to a different color and
   rebuild or wait for the dev reload. Every primary element should change: the Add and Save
   buttons, the checked box, the selected filter and the focus ring. Then revert the change.
4. **Keyboard (US3, SC-007)**: do the whole flow by Tab, Space, Enter and Escape. The focus
   ring must be clearly visible on every control, at full blue rather than a pale tint.
5. **Screen reader**: two todos with the same title are announced with their different times.
6. **Widths**:
   - 320, 768 and 1,440 px with no horizontal scroll (SC-006);
   - at 320 px, the checkbox stays beside the title;
   - at 200% zoom, nothing overlaps.
7. **Reduced motion**: with the OS "reduce motion" setting on, nothing animates.
8. **Performance (SC-005)**: seed 1,000 todos and reload. The list should be usable in under 2 s.
   Record the time and the built JS and CSS sizes, before and after, below.

## Results

Run on 2026-12-08 by `/speckit-implement`.

### Automated checks

| Check | Before (002) | After |
|-------|--------------|-------|
| Frontend tests | 57 passed (47 behavior + 10 contrast) | 100 passed: the same 47 behavior tests, 22 contrast checks, 30 theme-guard checks and 1 new hit-area test |
| Backend `uv run pytest` / `ruff check` | 61 passed / clean | 61 passed / clean |
| Built JS | 227.31 kB (71.25 kB gzip) | 286.01 kB (93.49 kB gzip) |
| Built CSS | 4.05 kB (1.38 kB gzip) | 33.60 kB (6.77 kB gzip) |
| Structure checks | — | pass: no native `<button>`, `<input>` or `<textarea>` in feature components |

FR-012: the only test edits are 3 structural assertions in `App.test.jsx`:
- the checkbox's disabled state is now `aria-disabled` instead of `toBeDisabled()`/`toBeEnabled()`;
- the completed row is marked with `data-completed` instead of the `.completed` class.

### "verify" items from research.md

- **§1 Checkbox**: renders `<span role="checkbox">` plus a hidden `<input>`. When disabled it
  gets `aria-disabled="true"` and `data-disabled`, not the native `disabled`. Clicking the
  wrapping `<label>` toggles it once, and Space toggles it too (test in `TodoItem.test.jsx`).
- **§6 Focus ring**: the scaffold uses `ring-3 ring-ring/50` in button, checkbox, input,
  textarea and toggle, and `outline-ring/50` in the base layer. All are now full opacity, with
  `pytodo:` comments. `--ring` is `var(--primary)`, so the blue is defined once.
- **§7 Button heights**: the sizes are xs 24, sm 28, default 32 and lg 36 px. None reaches
  40 px, so row, form and filter buttons add `h-10` through `className`.
- **§7 Destructive button**: it is not solid red. The base-nova style is a 10% red tint with
  red text: 4.81:1, and 4.43:1 for the blue focus ring on the tint. The scaffold's hover
  (a 20% tint, 4.07:1) and its focus ring (red at 20% opacity) failed AA. Hover now adds a
  border instead, and focus uses the shared ring.
- **§7 Default button hover**: the scaffold faded the blue to 80% opacity, leaving white text
  at 3.63:1. It now uses `hover:brightness-90`, which darkens it.
- **§7 Invalid fields**: `aria-invalid` styling turned inputs and textareas red, against FR-004.
  Removed with a `pytodo:` comment. `aria-invalid` itself is kept.
- **§7 Alert**: renders `role="alert"`, as the contract needs.
- **§8 ToggleGroup**: Base UI toggles do set `aria-pressed`, but the pressed style is the grey
  `bg-muted`. The fallback (three `Button`s) is used so the selected filter stays primary blue
  without restyling a component. `toggle.jsx` and `toggle-group.jsx` were removed, unused.
- **jsdom stubs (T012)**: none needed.
- **Web font**: `init` added Geist. It was uninstalled and the system font stack kept.

### Manual walk-through (steps 1–8)

**How it was run:** headless Google Chrome 158, driven over the DevTools protocol (the Claude in
Chrome extension was not connected). The app was the production build served by
`uv run pytodo` with a temporary SQLite database. Every check below passed.

| Step | Result |
|------|--------|
| 1. 002 baseline, steps 1–11 | **Pass**: empty state with the input focused; add with Enter (newest first, input cleared and focused); both validation messages; order kept after reload; tick (strikethrough, count updates, persists); edit by clicking the title, then Save; Escape restores and focus returns to Edit; Delete → No → Yes, with focus going to No, back to Delete, then to New todo; filters and their empty messages; a failed save shows "Couldn't save — please try again." and keeps the text; a 404 shows "This todo no longer exists." and removes the row. Steps 12–14 are covered by 4, 6 and 8 below |
| 2. Consistency (US2) | **Pass** (screenshots): one shared look; blue only on the primary action, the selected filter, checked boxes and focus; red only on "Delete?" and "Yes, delete"; messages are neutral |
| 3. Single theme (SC-004) | **Pass**: setting `--primary: #7C3AED` once recolors the Add button, the selected filter, the checked box and the focus ring (`rgb(37,99,235)` → `rgb(124,58,237)`) |
| 4. Keyboard (SC-007) | **Pass**: Tab order is input → Add → All → Active → Completed → checkbox → Edit → Delete → next row, and each stop shows a solid blue ring. Enter works on a filter and Space on a checkbox; Edit+Escape and Delete+Escape return focus |
| 5. Screen reader | **Pass** (accessibility tree): every checkbox and Edit/Delete button has the row's time as its description. Two todos created in the same minute still sound the same, because times show minutes only; that limit was already in 002 |
| 6. Widths and zoom (SC-006, FR-007, FR-008) | **Pass** at 320, 768 and 1,440 px, and at 720 px (200% zoom of 1,440): no horizontal scroll; checkbox beside the title; at 320 px the actions wrap below; hit areas 40×40; row buttons 40 px tall |
| 7. Reduced motion | **Pass**: button `transition-duration` goes from 0.15 s to 0.00001 s under `prefers-reduced-motion: reduce` |
| 8. Performance (SC-005) | **Pass**, 3 runs with 1,002 todos. The list was visible after 839 (cold), 137 and 127 ms, and the first toggle was saved and shown after 1,082, 290 and 456 ms. All under 2 s |

**Not covered:** Firefox, Safari and Edge, and a real screen reader such as VoiceOver. Only the
accessibility tree was checked.
