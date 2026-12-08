# Tasks: Migrate the Web App to shadcn/ui

**Input**: Design documents from `specs/003-shadcn-ui-migration/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ui-contract.md, quickstart.md

**Tests**: This feature adds no domain or application code, so Constitution IV does not require
new unit tests. The existing frontend behavior tests are the acceptance suite, and FR-012 forbids
weakening their expectations. The new theme guard tests are required by FR-005, SC-003 and
Constitution V.

**Environment**: Run Node from Homebrew with `export PATH=/opt/homebrew/bin:$PATH`; the default
v22.13 is too old. Run all commands in `frontend/` unless stated otherwise.

## Phase 1: Setup

- [X] T001 Record the baseline before any change. Run `npm test -- --run` and `npm run build`, then note the passing test count and the built JS and CSS sizes in the Results section of specs/003-shadcn-ui-migration/quickstart.md
- [X] T002 Install Tailwind CSS v4 by running `npm i tailwindcss @tailwindcss/vite`. This updates frontend/package.json and frontend/package-lock.json
- [X] T003 Update frontend/vite.config.js:
  - add the `tailwindcss()` plugin next to `react()`;
  - add `resolve.alias` with `'@'` pointing to `path.resolve(import.meta.dirname, './src')`;
  - keep the proxy, outDir and test settings unchanged.
- [X] T004 [P] Create frontend/jsconfig.json with `{"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["./src/*"]}}}`
- [X] T005 Create frontend/src/index.css containing `@import "tailwindcss";`. Switch frontend/src/main.jsx to import `./index.css` instead of `./styles.css`, but keep styles.css for now.
- [X] T006 Run `npx shadcn@latest init` and choose Base UI, the `neutral` base color and CSS variables (research §4).
  - Confirm that frontend/components.json has `"tsx": false` and that the aliases use `@/components`, `@/components/ui` and `@/lib`.
  - Confirm that frontend/src/lib/utils.js exists.
  - If init added a web font, remove it, so the system font stack stays.
- [X] T007 Run `npx shadcn@latest add button input textarea checkbox label toggle-group alert card empty`. This generates files in frontend/src/components/ui/.

## Phase 2: Foundational (blocks all stories)

- [X] T008 In the first `:root` block of frontend/src/index.css, replace the scaffolded light values with the hex palette in research.md §5 (`--background` through `--radius`).
  - Leave the `.dark`, `chart-*` and `sidebar-*` values untouched.
  - In the base layer, set `body` to `bg-background text-foreground` with the 002 system font stack.
- [X] T009 Add the reduced-motion rule from research.md §9 to the base layer of frontend/src/index.css
- [X] T010 Check the generated frontend/src/components/ui/*.jsx files and record the outcome of each "verify" item in the Results section of quickstart.md:
  - the focus-ring classes;
  - the Button heights for each size;
  - the attributes the Checkbox exposes when disabled;
  - whether ToggleGroup items set `aria-pressed` and whether the group has `role="group"`.
- [X] T011 Change every translucent ring class, such as `ring-ring/50`, to full opacity (`ring-ring`) in frontend/src/components/ui/*.jsx. Mark each edited line with the comment `pytodo: full-opacity focus ring (FR-005)` (research §6).
- [X] T012 [P] If running the existing suite under Base UI shows missing jsdom APIs, such as `PointerEvent` or `ResizeObserver`, add minimal stubs to frontend/src/test/setup.js. Skip this task if none are needed.

**Checkpoint**: the theme and components are in place, and the app still renders with the old feature components.

## Phase 3: User Story 1 - Everything still works the same (P1) 🎯 MVP

**Goal**: rebuild every feature component from `ui/` components, with no change in behavior.

**Independent Test**: `npm test -- --run`. All 002 behavior tests pass, with only structural query updates.

- [X] T013 [P] [US1] Rewrite frontend/src/components/NewTodoForm.jsx:
  - use `Input` (with `aria-invalid` when there is a message), a `Button` for Add (default variant) and an `Alert` (default variant) for the form message;
  - keep `role="alert"`, all the wording, the `inputRef`, and the save-and-restore logic;
  - lay it out with Tailwind utilities, using no color literals.
- [X] T014 [P] [US1] Rewrite frontend/src/components/FilterBar.jsx:
  - use `ToggleGroup` with `multiple={false}`, `value={[filter]}` and `aria-label="Filter todos"`, and ignore an empty `onValueChange` (data-model.md);
  - keep the `aria-live` count;
  - if T010 found no `aria-pressed` or no group role, use the fallback in research §8 instead.
- [X] T015 [US1] Rewrite frontend/src/components/TodoItem.jsx, view mode:
  - use `Checkbox` with `onCheckedChange`, `aria-label` and `aria-describedby`, inside the 40×40 `<label>`;
  - use `Button` variant `ghost` for Edit and Delete, sized at 40 px or more per T010;
  - for the confirmation, use the "Delete?" label with `text-destructive`, `Button variant="destructive"` for "Yes, delete" and `Button variant="outline"` for "No";
  - use an `Alert` for the row message;
  - keep every aria attribute, ref and focus effect, and the 320 px layout (checkbox beside the title, actions wrapping below).
- [X] T016 [US1] Rewrite edit mode in frontend/src/components/TodoItem.jsx:
  - use `Input` and `Textarea` with `Label className="sr-only"`;
  - use `Button` for Save (default variant) and Cancel (ghost);
  - keep the Enter, Escape and Ctrl/Cmd+Enter handling and the focus return.
- [X] T017 [US1] Rewrite frontend/src/App.jsx:
  - put the list `ul` inside a `Card`;
  - use `Empty` for the Loading, load-failed and empty states, with the exact wording and a `Button` for "Try again";
  - use an `Alert` for the list notice;
  - lay out the centered column (max width 640 px) with Tailwind;
  - keep all state and handlers unchanged.
- [X] T018 [US1] Update structural queries only in frontend/src/test/App.test.jsx and frontend/src/test/TodoItem.test.jsx. For example, for the checkbox's disabled state, assert the attribute recorded in T010 in place of `toBeDisabled()`. Do not remove a test or loosen an expectation (FR-012).
- [X] T019 [US1] Delete frontend/src/styles.css and remove any reference to it.
- [X] T020 [US1] Run `npm test -- --run` and `npm run build`. All tests pass, and the test count is at least the T001 baseline.

**Checkpoint**: the app works identically and is built on shadcn/ui. US1 is shippable.

## Phase 4: User Story 2 - Consistent, polished look (P2)

**Goal**: one theme and no one-off colors, with red reserved for the delete confirmation.

**Independent Test**: `theme.test.js` passes, and the manual "single theme" swap works (quickstart step 3).

- [X] T021 [P] [US2] Create frontend/src/test/theme.test.js. It fails if any `src/**/*.jsx` file outside `test/` contains:
  - a hex, `rgb(`, `hsl(` or `oklch(` color literal;
  - a Tailwind palette color class matching `/\b(bg|text|border|ring|fill|stroke)-(red|blue|gray|slate|zinc|neutral|green|...)-\d{2,3}\b/`;
  - an arbitrary color value such as `bg-[#…]`.
- [X] T022 [US2] In frontend/src/test/theme.test.js, assert that `destructive` appears only in frontend/src/components/TodoItem.jsx, in the confirmation, and that no `Alert` uses `variant="destructive"` (FR-004).
- [X] T023 [US2] Fix any violations T021 or T022 find in the feature components, then re-run `npm test -- --run`.

## Phase 5: User Story 3 - Stays accessible (P3)

**Goal**: AA contrast against the new theme, a visible full-opacity focus ring, and accessible names unchanged.

**Independent Test**: the contrast and theme tests pass, and a keyboard-only walk-through succeeds.

- [X] T024 [P] [US3] Retarget frontend/src/test/contrast.test.js:
  - read `../index.css` and the first `:root` block;
  - assert every pair in research §5: text on background, card, muted, secondary and accent; muted-foreground on card, background and muted; primary on card and background; primary-foreground on primary; destructive on card; white on destructive; input on card and background at 3:1 or more; ring on card at 3:1 or more.
- [X] T025 [US3] In frontend/src/test/theme.test.js, add an assertion that no file in `src/components/ui/` contains `ring-ring/` with an opacity suffix (research §6)
- [X] T026 [US3] In frontend/src/test/TodoItem.test.jsx, add a test that clicking the 40×40 label area toggles the Checkbox, which is the label-click check from research §7. If Base UI fails it, switch the wrapper to the `htmlFor`/`id` pattern.

## Phase 6: Polish & Cross-Cutting

- [X] T027 [P] Update the web app section of README.md:
  - say the UI uses shadcn/ui on Tailwind;
  - explain how to add a component (`npx shadcn@latest add <name>`);
  - state the rule that colors live only in `src/index.css`.
- [X] T028 Run the structure checks in specs/003-shadcn-ui-migration/quickstart.md. There must be no native `<button>`, `<input>` or `<textarea>` in the feature components (SC-002).
- [X] T029 Run the full verification from the repository root: `uv run pytest`, `uv run ruff check`, and `npm test -- --run` plus `npm run build` in frontend/.
- [X] T030 Do the manual walk-through, quickstart steps 1–8, in a browser:
  - the 002 baseline steps;
  - the theme swap;
  - keyboard and screen reader;
  - 320, 768 and 1,440 px widths and 200% zoom;
  - reduced motion;
  - 1,000 todos in under 2 s.

  Record the timings, the bundle sizes and any findings in the quickstart Results section.

## Dependencies

- Setup (T001–T007) comes before Foundational (T008–T012), which comes before US1 (T013–T020).
- US2 and US3 depend on US1, because their guards check the rewritten components. US2 and US3 are independent of each other.
- Polish (T027–T030) comes after all stories.
- Within US1, T013, T014 and T015/T016 touch different files and can run in parallel. T016 follows T015, because they edit the same file. T017 can run beside them, and T018–T020 come last.

## Parallel Examples

- **Setup**: T004 can run alongside T002 and T003.
- **US1**: T013 (NewTodoForm), T014 (FilterBar), T015 then T016 (TodoItem), and T017 (App).
- **After US1**: T021 (US2) and T024 (US3).

## Implementation Strategy

1. **MVP**: Phases 1–3 deliver a working app on shadcn/ui with identical behavior. Stop there and validate with the 002 test suite.
2. **Then US2 and US3**: these add the automated guards that keep the theme and accessibility from regressing.
3. **Finish with Polish**: the manual walk-through, the performance check and the README.

## Phase 7: Convergence

- [X] T031 Make a disabled Checkbox look disabled on its own, by adding `data-disabled:cursor-not-allowed data-disabled:opacity-50` to frontend/src/components/ui/checkbox.jsx with a `// pytodo:` comment. Base UI renders a `<span>`, so the scaffold's `disabled:` variants never apply. Do this per spec Edge Cases ("a row that is saving … its controls look disabled") (partial)
- [X] T032 Update the docs to the filter decision that was built: replace the ToggleGroup value mapping in specs/003-shadcn-ui-migration/data-model.md with the three `Button`s plus `aria-pressed` design, and drop `toggle-group, toggle` from the expected `ui/` list in specs/003-shadcn-ui-migration/quickstart.md, per plan: research §8 outcome (contradicts)
