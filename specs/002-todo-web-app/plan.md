# Implementation Plan: PyTodo Web App

**Branch**: `002-todo-web-app` | **Date**: 2026-12-07 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/002-todo-web-app/spec.md`

## Summary

A single-screen React web app for PyTodo: add, complete, edit, delete and filter todos in a
minimalist, high-contrast UI. It is a new **inbound adapter** that talks to the existing
`/todos` REST API from feature 001 (no API changes). Built with Vite into static files that
the FastAPI composition root serves at `/`; in development the Vite dev server proxies
`/todos` to the API. State uses React built-ins with pessimistic updates; styling is one CSS
file with eight design tokens that meet WCAG 2.1 AA. See [research.md](./research.md).

## Technical Context

**Language/Version**: JavaScript (ES2023, JSX) for the web app; Python 3.14 unchanged for the
backend

**Primary Dependencies**: React 19.3, React DOM 19.3 (runtime, bundled into static files);
Vite 8 + `@vitejs/plugin-react` (build/dev only). Backend: none new — `StaticFiles` comes
with FastAPI/Starlette

**Storage**: N/A — uses the existing SQLite-backed API; browser holds view state only

**Testing**: Vitest 5 + React Testing Library 16 + user-event + jest-dom + jsdom (frontend);
pytest (backend integration test for serving the app)

**Target Platform**: Current Chrome, Firefox, Safari, Edge; phone to desktop (320–1,440 px+)

**Project Type**: web application (existing Python API + new browser frontend)

**Performance Goals**: List interactive < 2 s for 1,000 todos (SC-003); action result on
screen < 1 s (SC-004)

**Constraints**: Same origin as API (no CORS); WCAG 2.1 AA contrast and full keyboard use
(FR-013, FR-014); no page reloads (FR-009); never show unsaved changes; times in
Asia/Jakarta (FR-011)

**Scale/Scope**: One screen, ~5 components, single user, ≤ ~1,000 todos

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|-----------|------|--------------|-------------|
| I. Hexagonal Architecture | New code in the right layer; dependencies point inward; wiring only in the composition root | ✅ Web UI is an inbound adapter | ✅ Frontend depends only on the HTTP contract; static mount added in `app.py` (composition root) only; domain/application untouched; `tests/unit/test_architecture.py` still applies |
| II. Fully Documented Code | Docstrings + type hints on public Python; documented contracts | ✅ Planned | ✅ `create_app(web_dir=...)` docstring updated; UI contract in contracts/ui-contract.md; JSDoc on exported JS modules/components (constitution is Python-scoped; applied in spirit) |
| III. API Specification (OpenAPI) | New/changed endpoints documented | ✅ No endpoint changes | ✅ 001 OpenAPI unchanged; static mount is not an API endpoint and stays out of `/openapi.json` (asserted by test) |
| IV. Unit Testing | Domain + use cases unit-tested without infrastructure | ✅ No new domain/application code | ✅ Existing suite unchanged; frontend tests stub `fetch` (no real server); backend mount covered by integration test |
| Tech constraints | Python ≥ 3.14 with uv; new runtime deps justified | ⚠️ Adds a JS toolchain | ⚠️ Justified below (user requirement: React) |

**Result**: PASS with one justified deviation (see Complexity Tracking).

## Project Structure

### Documentation (this feature)

```text
specs/002-todo-web-app/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output (view state; Todo reused from 001)
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── ui-contract.md   # Phase 1 output (screen, accessible names, messages)
└── tasks.md             # Phase 2 output (/speckit-tasks - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
src/pytodo/
├── app.py                       # CHANGED: create_app(..., web_dir) mounts StaticFiles at "/" if built
└── adapters/
    └── web/
        └── static/              # NEW, git-ignored: Vite build output (index.html, assets/)

frontend/                        # NEW: React web app (inbound adapter source)
├── package.json                 # scripts: dev, build, test
├── vite.config.js               # react plugin; dev proxy /todos → :8000; outDir ../src/pytodo/adapters/web/static; vitest jsdom
├── index.html
└── src/
    ├── main.jsx                 # mounts <App/>
    ├── App.jsx                  # list state, load, filter, count; renders form/filter/list
    ├── api.js                   # fetch wrappers for the 5 operations + error → message mapping
    ├── format.js                # Asia/Jakarta time formatting, "N items left"
    ├── components/
    │   ├── NewTodoForm.jsx
    │   ├── FilterBar.jsx
    │   └── TodoItem.jsx         # toggle, inline edit, inline delete confirm
    ├── styles.css               # tokens (research §8) + layout
    └── test/
        ├── setup.js             # jest-dom matchers, fetch stub helper
        ├── api.test.js
        ├── App.test.jsx         # US1, US2, US5 + load error
        ├── TodoItem.test.jsx    # US3, US4, 404 handling
        └── contrast.test.js     # parses styles.css :root tokens, asserts AA ratios

tests/integration/
└── test_web_app.py              # NEW: "/" serves index.html; /todos & /openapi.json unaffected; no mount when unbuilt

.gitignore                       # CHANGED: frontend/node_modules, src/pytodo/adapters/web/static/
```

**Structure Decision**: Keep the existing single Python package and add a sibling `frontend/`
for the React source. The built output lands inside the package under `adapters/web/` because
the browser UI is an inbound adapter, and so `uv run pytodo` can serve it without path
configuration. The only Python change is the mount in the composition root.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Second language/toolchain (JavaScript + Node/npm) beyond the Python-only Technology Constraints | User explicitly requires React.js; a browser UI needs browser code | Server-rendered Jinja/HTMX pages stay Python-only but do not meet the stated React requirement. Node is build/dev-time only; production still runs one Python process serving static files |
