# Data Model: Migrate the Web App to shadcn/ui

## Domain data

The domain data is unchanged. The **Todo** entity from feature 001 and the client view state
from feature 002 ([../002-todo-web-app/data-model.md](../002-todo-web-app/data-model.md)) stay
as they are: `todos`, `status`, `pendingIds`, `rowErrors`, `notice` and `filter`. No API
fields, validation rules or state transitions change.

The filter state stays a single string, `'all'`, `'active'` or `'completed'`, as in 002. It
is rendered as three `Button`s in a `role="group"` labelled "Filter todos". The current one has
`aria-pressed="true"` and the `default` (primary) variant, and the others are `ghost`. Clicking
the current filter leaves it selected, so exactly one filter is always active. A ToggleGroup
was considered but not used (research.md §8 outcome).

## Theme (design-time model)

The theme is a set of CSS variables in the first `:root` block of `frontend/src/index.css`.
It is the **single definition** that SC-003 and SC-004 refer to.

| Group | Variables | Constraint |
|-------|-----------|------------|
| Surfaces | `--background`, `--card`, `--popover`, `--muted`, `--secondary`, `--accent` | backgrounds that text sits on |
| Text | `--foreground`, `--card-foreground`, `--muted-foreground`, `--primary-foreground`, `--secondary-foreground`, `--accent-foreground` | ≥ 4.5:1 on every surface it is used on |
| Roles | `--primary` (main action, focus, selected or checked), `--destructive` (delete confirmation only) | ≥ 4.5:1 as text on the surfaces; white on them ≥ 4.5:1 |
| Controls | `--input` (field and checkbox borders), `--ring` (focus ring, full opacity) | ≥ 3:1 on the surfaces |
| Decorative | `--border` | no minimum |
| Shape | `--radius` | 0.625rem |

The values and computed ratios are in [research.md §5](./research.md#5-theme-values).

**Invariants, enforced by tests:**

- Every color in `src/**/*.jsx` comes from a theme variable, through Tailwind classes such as
  `bg-primary` or `text-muted-foreground`. No color literals, palette classes or arbitrary
  color values are allowed.
- `--destructive` is used only by the "Yes, delete" button and the "Delete?" label.
