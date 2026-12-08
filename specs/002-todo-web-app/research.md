# Research: PyTodo Web App

Phase 0 output for [plan.md](./plan.md). Each section: Decision / Rationale / Alternatives.

## 1. UI library and language

- **Decision**: React 19 (user requirement) written in plain JavaScript (`.jsx`), with JSDoc
  on exported functions and components.
- **Rationale**: The user asked for "React.js". One screen with five interactions does not
  need a type checker to stay correct; JSDoc keeps the documentation spirit of Constitution II.
- **Alternatives**: TypeScript — safer API typing, but adds `tsc` config and a second type
  system for ~6 small files. Can be adopted later without changing the design.

## 2. Build tool

- **Decision**: Vite 8 with `@vitejs/plugin-react`. `npm` as package manager (ships with Node).
- **Rationale**: Standard React starter today; instant dev server with a built-in proxy and
  a production build that emits plain static files.
- **Alternatives**: Next.js / React Router framework mode — server rendering and routing are
  unused for a single screen served by FastAPI. Create React App — deprecated.

## 3. How the browser reaches the API

- **Decision**: Same origin. In production FastAPI serves the built files; in development the
  Vite dev server proxies `/todos` to `http://127.0.0.1:8000`.
- **Rationale**: No CORS configuration, no API URL setting, matches the spec assumption
  "served by the same PyTodo application".
- **Alternatives**: Separate static host + CORS middleware — extra config and a second thing
  to deploy, for no user benefit.

## 4. Serving the built app from FastAPI

- **Decision**: Vite builds into `src/pytodo/adapters/web/static/` (git-ignored). The
  composition root mounts it with Starlette `StaticFiles(directory=..., html=True)` at `/`,
  **after** the API router, and only if the directory exists. `create_app` gains a
  `web_dir: Path | None` parameter so tests can point it at a temp folder.
- **Rationale**: ~5 lines of Python; `StaticFiles` ships with FastAPI (no new dependency);
  building into the package means `uv run pytodo` serves the UI with no extra path config.
  Mounting last keeps `/todos`, `/docs`, `/openapi.json` unchanged; the mount is not part of
  the OpenAPI schema. Skipping the mount when unbuilt keeps API-only use and the existing
  tests working.
- **Alternatives**: A catch-all route returning `index.html` — needed only for client-side
  routing, which this app does not have. `frontend/dist` outside the package — the installed
  package could not locate it.

## 5. API contract

- **Decision**: Reuse the five operations of feature 001 unchanged
  ([../001-todo-crud/contracts/openapi.yaml](../001-todo-crud/contracts/openapi.yaml)).
  Filtering and the remaining count are computed in the browser from the full list.
- **Rationale**: `GET /todos` already returns everything newest first (≤ ~1,000 items);
  `PATCH` already supports partial updates and `description: null` to clear. No backend
  change is needed for any user story.
- **Alternatives**: Server-side `?completed=` filter — premature for ≤ 1,000 items and would
  change the 001 contract.

## 6. State and data fetching

- **Decision**: React built-ins only (`useState`/`useEffect` in `App`), native `fetch` in one
  small `api.js` module. **Pessimistic updates**: the list changes only after the server
  confirms; the affected row/input is disabled while its request is in flight.
- **Rationale**: Spec edge case: "the list never shows a change that was not actually saved"
  and FR-016 (no duplicate submissions). A local server answers well within the 1 s target
  (SC-004), so optimism buys nothing.
- **Alternatives**: TanStack Query / Redux / Zustand — caching, retries and global stores are
  unnecessary for one list on one screen. Optimistic updates — need rollback logic and can
  briefly show unsaved state.

## 7. Error mapping

- **Decision**: `api.js` turns responses into one of three user messages:
  - `422` → the first item's `msg` mapped to plain text per field (e.g. title too short →
    "Please enter a title."; too long → "Title can be at most 200 characters."); any other
    type for that field → "Please check the title." / "Please check the description.".
  - `404` → "This todo no longer exists." and the row is removed from view.
  - Network error / `5xx` → "Couldn't save — please try again." (or "Couldn't load your
    todos" for the initial list), with the user's typed text kept.
- **Rationale**: FR-010 forbids raw codes. The browser also validates title length before
  sending (instant feedback); the server stays the source of truth.

## 8. Styling and visual system

- **Decision**: One hand-written `styles.css` using CSS custom properties; system font stack;
  no UI kit or CSS framework. Single centered column, max width ~640 px.

  | Token | Value | Use | Contrast |
  |-------|-------|-----|----------|
  | `--bg` | `#F7F8FA` | page background | — |
  | `--surface` | `#FFFFFF` | list card, input | — |
  | `--text` | `#1F2328` | titles, body | 15.8:1 on surface |
  | `--muted` | `#5B6472` | descriptions, times, completed titles | 5.98:1 on surface |
  | `--accent` | `#2563EB` | Add button, checked box, focus ring, active filter | 5.17:1 on surface; white on accent 5.17:1 |
  | `--danger` | `#C62828` | delete confirmation only | 5.62:1 on surface |
  | `--control-border` | `#767E8B` | input / checkbox borders | 4.1:1 (≥ 3:1 for UI) |
  | `--divider` | `#E6E8EC` | row separators (decorative) | n/a |

- **Rationale**: Meets FR-012 (one accent, whitespace, no decoration) and FR-013 (all text
  ≥ 4.5:1, controls ≥ 3:1, values computed with the WCAG formula). Completed state uses a
  checked box **and** strikethrough + muted text, so it is not color-only.
- **Alternatives**: Tailwind / component libraries — a build plugin and hundreds of
  utilities for a palette of eight colors. Dark mode — out of scope (spec Assumptions).

## 9. Time display

- **Decision**: `Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Jakarta', dateStyle:
  'medium', timeStyle: 'short' })` plus a literal " WIB" suffix, e.g. "7 Dec 2026, 16:30 WIB".
- **Rationale**: FR-011; built into every target browser, no date library.

## 10. Delete confirmation

- **Decision**: Inline confirm inside the row: the Delete button turns into "Delete?
  **Yes** / No"; focus moves to "No"; Escape cancels.
- **Rationale**: Keeps the minimalist single-surface feel, fully keyboard accessible
  (FR-014). `window.confirm` is unstyled and jarring; a modal dialog is more code and more
  visual weight for a two-button choice.

## 11. Testing

- **Decision**:
  - Frontend: Vitest 5 + React Testing Library 16 + `@testing-library/user-event` + jsdom,
    with `fetch` stubbed (no real server) — covers each user story's acceptance scenarios and
    the error mapping. A small test parses `:root` tokens from `styles.css` and asserts the
    contrast pairs in §8 (guards SC-005 against future color edits).
  - Backend: one integration test that `create_app(web_dir=tmp)` serves `index.html` at `/`
    while `/todos` and `/openapi.json` still work, and that no mount happens when the folder
    is missing.
- **Rationale**: Constitution IV requires isolated unit tests; this feature adds no domain or
  application code, so the new tests sit at the adapter edges.
- **Alternatives**: Playwright end-to-end — real-browser coverage of SC-006, but a large
  install; the quickstart's manual checks cover it for now.

## 12. Toolchain availability

- Node 26 and npm 11 are installed locally. Python side unchanged (uv, Python 3.14).
- Package versions current at planning time: react/react-dom 19.3, vite 8.4,
  @vitejs/plugin-react 6.3, vitest 5.1, @testing-library/react 16.3,
  @testing-library/user-event 14.6, @testing-library/jest-dom 8.0, jsdom 31.0.
