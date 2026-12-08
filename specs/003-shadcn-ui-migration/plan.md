# Implementation Plan: Migrate the Web App to shadcn/ui

**Branch**: `003-shadcn-ui-migration` | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/003-shadcn-ui-migration/spec.md`

## Summary

This plan restyles the feature 002 web app with shadcn/ui components on Tailwind CSS v4, as
Constitution v1.2.0 Principle V now requires. Behavior does not change: every text string,
keyboard path and focus movement stays the same. The work replaces the hand-written
`styles.css` and native controls:

- **Theme**: one `index.css` theme carries 002's colors, mapped onto the shadcn variables.
- **Components**: generated shadcn components, all on Base UI primitives, replace the native
  controls:
  - Button, Input, Textarea, Checkbox and Label;
  - ToggleGroup for the filters;
  - Alert for messages;
  - Card for the list surface;
  - Empty for the loading, error and empty states.
- **Tests**: two automated guards keep the theme in line. One checks WCAG contrast; the other
  checks for hard-coded colors and a translucent focus ring.

There are no backend or API changes. See [research.md](./research.md).

## Technical Context

**Language/Version**: JavaScript (ES2023, JSX), unchanged. Python 3.14 backend, untouched.

**Primary Dependencies**:
- Kept: React 19.3 and Vite 8.
- Added: Tailwind CSS 4.3 with `@tailwindcss/vite`, and shadcn/ui through the shadcn CLI
  4.24.
- Brought in by shadcn/ui: `@base-ui/react` 1.9, `class-variance-authority`, `cn` /
  `tailwind-merge`, `lucide-react` and `tw-animate-css`.

**Storage**: N/A. There is no data change.

**Testing**: Vitest 5, React Testing Library 16, user-event, jest-dom and jsdom, all
unchanged. The contrast test is retargeted to the new theme, and a new `theme.test.js` is
added. pytest runs unchanged.

**Target Platform**: Current Chrome, Firefox, Safari and Edge, at widths from 320 to 1,440 px
and up. Same as 002.

**Project Type**: Web application. This change is frontend-only.

**Performance Goals**: The list is usable within 2 s with 1,000 todos (SC-005). 002 measured
243 ms.

**Constraints**:
- All behavior is identical to 002 (FR-001).
- WCAG 2.1 AA contrast, including the focus ring at 3:1 or more (FR-005).
- Row hit areas are at least 40×40 (FR-007).
- Red appears only on "Yes, delete" (FR-004).
- Light theme only (FR-009).
- The delete confirmation stays inline (FR-010).
- Same build output path and server mount (FR-011).

**Scale/Scope**: One screen, 4 feature components and 8 generated `ui/` components.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|-----------|------|--------------|-------------|
| I. Hexagonal Architecture | New code in the right layer | ✅ Frontend only (inbound adapter) | ✅ No Python changes. The build still lands in `adapters/web/static/` |
| II. Fully Documented Code | Documented public code | ✅ | ✅ JSDoc kept on the feature components. Generated `ui/` files keep shadcn's own form, and any edit to them carries a `pytodo:` comment |
| III. API Specification | Endpoint changes documented | ✅ None | ✅ None |
| IV. Unit Testing | Domain and use cases tested | ✅ No domain or application code | ✅ Backend suite unchanged. Frontend behavior tests keep their expectations (FR-012) |
| V. UI Design System | shadcn CLI into `components/ui/`; committed `components.json`; no hand-rolled duplicates; theme variables only; AA contrast tested; primitive accessibility kept; minimal, commented `ui/` edits | ✅ This feature exists to satisfy it | ✅ See the component mapping (research §7), theme (§5), contrast and no-hard-coded-color tests (§10), and the full-opacity ring edit (§6) |
| Tech constraints | React with shadcn/ui and Tailwind, built with Vite; dependencies justified | ✅ | ✅ Only shadcn/ui's own required packages are added, which the constitution counts as justified |

**Result**: PASS. The Complexity Tracking deviation in 002's plan (the JS toolchain) is now
covered by the constitution's Technology Constraints.

## Project Structure

### Documentation (this feature)

```text
specs/003-shadcn-ui-migration/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output (no data change; theme variable model)
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── ui-contract.md   # Phase 1 output (delta to 002's UI contract + component mapping)
└── tasks.md             # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
frontend/
├── package.json             # CHANGED: tailwindcss, @tailwindcss/vite + shadcn-installed deps
├── components.json          # NEW (committed): shadcn config, "tsx": false, Base UI, neutral, cssVariables
├── jsconfig.json            # NEW: "@/*" → "./src/*"
├── vite.config.js           # CHANGED: tailwindcss() plugin, resolve.alias "@" → ./src
└── src/
    ├── main.jsx             # CHANGED: import "./index.css"
    ├── index.css            # NEW: Tailwind + shadcn imports, :root theme (research §5), base layer, reduced-motion rule
    ├── styles.css           # REMOVED
    ├── lib/
    │   └── utils.js         # NEW (generated): cn re-export
    ├── App.jsx              # CHANGED: Card list surface, Empty states, Alert notice, Tailwind layout
    ├── components/
    │   ├── NewTodoForm.jsx  # CHANGED: Input, Button, Alert
    │   ├── FilterBar.jsx    # CHANGED: ToggleGroup (or Button fallback, research §8)
    │   ├── TodoItem.jsx     # CHANGED: Checkbox, Button, Input, Textarea, Label, Alert
    │   └── ui/              # NEW (generated by shadcn CLI)
    │       ├── alert.jsx  button.jsx  card.jsx  checkbox.jsx  empty.jsx
    │       ├── input.jsx  label.jsx   textarea.jsx   (toggle/toggle-group removed: research §8 outcome)
    └── test/
        ├── setup.js         # CHANGED only if Base UI needs jsdom stubs
        ├── App.test.jsx     # structural query updates only
        ├── TodoItem.test.jsx# structural query updates only
        ├── api.test.js      # unchanged
        ├── contrast.test.js # CHANGED: reads index.css shadcn variables
        └── theme.test.js    # NEW: no hard-coded colors; no translucent ring in ui/

README.md                    # CHANGED: web app section mentions shadcn/ui + adding components
```

`api.js` and `format.js` are unchanged, and so is all Python code.

**Structure Decision**: Keep feature 002's layout. shadcn's generated components go in
`src/components/ui/`, where the constitution requires them. The feature components stay where
they are and compose those `ui/` components. There is no new top-level directory.

## Complexity Tracking

No violations to justify. Constitution V explicitly allows the one deliberate edit to
generated files: the full-opacity focus ring (research §6), marked with comments.
