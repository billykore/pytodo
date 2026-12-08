# Research: Migrate the Web App to shadcn/ui

Facts about shadcn/ui come from ui.shadcn.com and base-ui.com, read on 2026-12-08. Package
versions come from the npm registry on the same day. Items marked **verify** are docs gaps that
the implementation must check on the generated code before relying on them.

## 1. Primitive library: Base UI

- **Decision**: Use Base UI, which `shadcn init` picks by default since July 2026.
- **Rationale**: Base UI is the documented default, the component docs open on its tab, and
  new blocks and components target it first. Radix is still supported but is no longer the
  path of least resistance.
- **Consequence**: Base UI's `Checkbox.Root` renders a `<span>` plus a hidden
  `<input type="checkbox">`, and it exposes disabled as `data-disabled`. Tests that use
  `toBeDisabled()` on the checkbox may need to assert the span's disabled attribute instead.
  That is a structural change, which spec FR-012 allows. **verify** the exact attribute after
  `add checkbox`.
- **Alternatives**: Radix (`shadcn init -b radix`) renders the checkbox as a `<button
  role="checkbox">`, so the existing `toBeDisabled()` assertions would keep working unchanged.
  It is rejected as the default, but it is the fallback if Base UI blocks a requirement (for
  example, the label-click toggle in §7).

## 2. Language: stay on JavaScript (JSX)

- **Decision**: Keep JSX. Set `"tsx": false` in `components.json`, and add `jsconfig.json` with
  `"paths": { "@/*": ["./src/*"] }` to match the Vite `@` alias.
- **Rationale**: shadcn's CLI emits `.jsx` when `tsx` is false. The constitution does not
  require TypeScript, and converting the whole app would be a rewrite outside this feature's
  scope. The docs recommend TypeScript, but JSX is a supported path.
- **Alternatives**: TypeScript. It gives better editor help for component props, but it means
  rewriting every file and adding a type-check step. Leave it for a later feature if wanted.

## 3. Styling engine: Tailwind CSS v4

- **Decision**: Use `tailwindcss@^4.3` with `@tailwindcss/vite`, and no `tailwind.config.js`.
  A new `src/index.css` starts with `@import "tailwindcss";` plus the shadcn imports, and
  replaces `src/styles.css`.
- **Rationale**: shadcn/ui requires Tailwind, and v4 with the Vite plugin is the documented
  setup. Unused utilities are not emitted, so the CSS stays small.
- **Alternatives**: none. Tailwind is a prerequisite of shadcn/ui (Constitution V).

## 4. Setup commands and dependencies

- **Decision**: Use npm, as in feature 002.
  1. `npm i tailwindcss @tailwindcss/vite`, then add the `tailwindcss()` plugin and the `@` →
     `./src` alias to `vite.config.js`.
  2. `npx shadcn@latest init`, choosing Base UI, base color `neutral` and CSS variables (the
     defaults). This writes `components.json`, `src/lib/utils.js` and the theme block in
     `src/index.css`, and installs `cn`, `class-variance-authority`, `@base-ui/react`,
     `lucide-react` and the animation CSS.
  3. `npx shadcn@latest add button input textarea checkbox label toggle-group alert card empty`
- **Versions on 2026-12-08**: shadcn CLI 4.24.1; tailwindcss and @tailwindcss/vite 4.3.5;
  @base-ui/react 1.9.0; class-variance-authority 0.7.1; tailwind-merge 3.7.3; lucide-react
  1.88.0; tw-animate-css 1.4.0.
- **Notes**:
  - Since September 2026, `cn` lives in the `cn` package, and `lib/utils` re-exports it.
  - `init` may add a web font. If it does, remove it and keep the system font stack from 002,
    which keeps first paint fast and the look unchanged.
- **Justification**: Constitution v1.2.0 counts shadcn/ui's own required dependencies as
  justified. No other new runtime dependency is added.

## 5. Theme values

- **Decision**: Replace the scaffolded neutral `oklch(...)` values in `:root` with feature
  002's palette, written as hex. Every pair below was computed with the WCAG formula and is
  asserted by `contrast.test.js`.

  | shadcn variable | Value | 002 token | Check |
  |-----------------|-------|-----------|-------|
  | `--background` | `#F7F8FA` | `--bg` | text 14.87:1 |
  | `--foreground` | `#1F2328` | `--text` | — |
  | `--card` / `--popover` | `#FFFFFF` | `--surface` | text 15.80:1 |
  | `--card-foreground` / `--popover-foreground` | `#1F2328` | `--text` | — |
  | `--primary` | `#2563EB` | `--accent` | 5.17:1 on card, 4.86:1 on background |
  | `--primary-foreground` | `#FFFFFF` | — | 5.17:1 on primary |
  | `--secondary` | `#EEF0F3` | — | text 13.84:1 |
  | `--secondary-foreground` | `#1F2328` | — | — |
  | `--muted` | `#F1F3F5` | — | muted text 5.38:1 |
  | `--muted-foreground` | `#5B6472` | `--muted` | 5.98:1 card, 5.63:1 background |
  | `--accent` (hover fill) | `#F1F3F5` | — | text 14.20:1, primary 4.65:1 |
  | `--accent-foreground` | `#1F2328` | — | — |
  | `--destructive` | `#C62828` | `--danger` | 5.62:1 on card; 4.81:1 on the 10% tint the destructive Button uses |
  | `--input` | `#767E8B` | `--control-border` | 4.10:1 card, 3.85:1 background (≥ 3:1) |
  | `--border` | `#E6E8EC` | `--divider` | decorative, no minimum |
  | `--ring` | `var(--primary)` | `--accent` | 5.17:1 on card (one definition of the blue, SC-004) |
  | `--radius` | `0.625rem` | 10 px | — |

- **Rationale**: Hex keeps the ratios identical to what 002 shipped, and it lets the contrast
  test stay a simple parser. shadcn accepts any CSS color in these variables.
- **Naming trap**: 002's "accent" (blue) is shadcn's **`--primary`**. shadcn's `--accent` is the
  pale hover fill. The plan, the contract and the tests use shadcn's names from here on.
- **Out of scope**: the `.dark` block, `chart-*` and `sidebar-*` values. Leave them as
  scaffolded. They are unused, and the contrast test ignores them.

## 6. Focus indicator

> **Outcome**: confirmed `ring-ring/50` in 5 components and `outline-ring/50` in the base
> layer. All are now full opacity, and `--ring: var(--primary)`. The destructive and default
> Button hovers were also adjusted to keep AA, and red invalid-field styling was removed
> (FR-004). See quickstart Results.

- **Decision**: The focus ring MUST be drawn with `--ring` at full opacity. The shadcn
  components are expected to use a translucent ring such as `ring-ring/50`. At 50% opacity,
  `#2563EB` over white blends to about `#92B1F5`, roughly 2.2:1, which fails FR-005's 3:1.
  After `add`, change any translucent ring class in `components/ui/` to full opacity, and mark
  each edit with the comment `pytodo: full-opacity focus ring (FR-005)`. That is the minimal
  edit that Constitution V allows.
- **Guard**: `theme.test.js` fails if any file in `components/ui/` uses a `ring-ring/<n>` class.
- **verify**: check the actual ring classes in the generated files. The Button docs page does
  not show them.

## 7. Component mapping

| UI element (002 contract) | Component | Notes |
|---------------------------|-----------|-------|
| New todo input, edit title | `Input` | `aria-invalid` for validation errors |
| Edit description | `Textarea` | |
| Visually hidden "Title" / "Description" labels | `Label` + `sr-only` | |
| Add, Save, Cancel, Edit, Delete, No, Try again | `Button` | Add and Save use `default` (primary); Edit, Delete and Cancel use `ghost`; No uses `outline` |
| "Yes, delete" | `Button variant="destructive"` | the only red control (FR-004) |
| Complete toggle | `Checkbox` | wrapped in the 40×40 `<label>` hit area; `onCheckedChange`. **verify** that clicking the label toggles it |
| Filter All / Active / Completed | `ToggleGroup` + `ToggleGroupItem` | `aria-label="Filter todos"`; see §8 |
| Form message, row message, list notice | `Alert` (default variant only) | keeps `role="alert"`; the `destructive` variant is forbidden (FR-004) |
| List surface | `Card` | rows stay `li` elements laid out with utilities; a row is layout, not a control |
| Loading, load error, empty states | `Empty` | keeps the exact wording; "Try again" is a `Button` in `EmptyContent` |

- **Hit areas (FR-007)**: row buttons use a `Button` size that is at least 40 px tall. `lg` is
  expected to be 40 px; **verify** the height after `add`. If no size reaches 40 px, add `h-10`
  through `className`, which is composition through `cn` rather than a restyle. The checkbox
  stays 16 px visually, inside the 40×40 label.

## 8. Filter toggle semantics

> **Outcome (implementation)**: the fallback was used. Base UI toggles set `aria-pressed`, but
> the pressed style is grey `bg-muted`, so three `Button`s keep the selected filter blue
> (`default`, with `ghost` for the others). See quickstart Results.

- **Decision**: Use `ToggleGroup` with single selection (`multiple={false}`) and
  `value={[filter]}`. `onValueChange` ignores an empty array, so clicking the active filter
  cannot leave nothing selected.
- **verify**: the docs do not say whether items set `aria-pressed` or whether the group has
  `role="group"`. The 002 contract and its tests rely on both.
- **Fallback**: if either is missing, render three `Button`s with `aria-pressed`, using variant
  `outline` for the selected one and `ghost` for the others, inside `<div role="group"
  aria-label="Filter todos">`. These are still design-system components, so FR-002 holds.

## 9. Motion

- **Decision**: Add one rule to the base layer of `index.css`. Under
  `@media (prefers-reduced-motion: reduce)`, set animation and transition durations to
  `0.01ms !important` on all elements.
- **Rationale**: This covers the spec's reduced-motion edge case for any transition the
  components bring, without editing each component.

## 10. Testing

- **Decision**:
  - Keep every existing test's expectations, per FR-012. Update only structural queries, such as
    the checkbox disabled assertion in §1.
  - **contrast.test.js**: read `src/index.css` instead of `styles.css`, take the shadcn variable
    names from the first `:root` block, and assert every pair in §5.
  - **New theme.test.js**:
    - No hard-coded colors outside the theme: scan `src/**/*.jsx` for hex, `rgb(`, `hsl(` and
      `oklch(` literals, and for Tailwind palette color classes such as `text-red-600` or
      `bg-[#…]`. This covers SC-003 and therefore SC-004.
    - No translucent focus ring in `components/ui/` (§6).
  - If Base UI needs browser APIs that jsdom lacks, such as `PointerEvent` or `ResizeObserver`,
    add minimal stubs in `src/test/setup.js`.
- **Alternatives**: visual regression snapshots. They are brittle for a restyle whose whole
  point is to change pixels. The quickstart's manual review covers the look.

## 11. Performance

- **Decision**: Re-measure SC-005 with 1,000 todos, as in 002, where it took 243 ms. Base UI
  adds some JavaScript per row, through `Checkbox` and the `Button`s. Record the bundle size
  before and after in the quickstart results.
- **Mitigation if it exceeds 2 s**: no virtualization is planned. First check for unnecessary
  re-renders.
