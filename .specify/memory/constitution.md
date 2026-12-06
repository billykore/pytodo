<!--
Sync Impact Report
- Version change: 1.0.0 → 1.1.0
- Modified principles: none renamed
- Added principles: IV. Unit Testing
- Added sections: none
- Removed sections: none
- Other changes: Technology Constraints and Development Workflow now reference unit tests
- Templates:
  - ✅ .specify/templates/tasks-template.md — unit tests changed from OPTIONAL to MANDATORY
    per user story; contract/integration tests remain OPTIONAL
  - ✅ .specify/templates/plan-template.md — Constitution Check gates are derived from this file; no edit needed
  - ✅ .specify/templates/spec-template.md — no mandatory section changes required
  - ✅ .specify/templates/commands/*.md — directory not present
  - ⚠ README.md — empty; add project overview, test command, and link to /docs once the API exists
- Deferred TODOs: none
-->

# PyTodo Constitution

## Core Principles

### I. Hexagonal Architecture

PyTodo is a todo list application structured as ports and adapters.

- The **domain** (entities, value objects, business rules) MUST NOT import from any
  framework, database driver, or transport library (e.g., FastAPI, SQL clients).
- The **application** layer (use cases / services) MUST depend only on the domain and on
  **ports** (abstract interfaces, e.g., `typing.Protocol` or `abc.ABC`) that it defines.
- **Adapters** implement ports: inbound adapters (HTTP/FastAPI routers, CLI) call use cases;
  outbound adapters (repositories, external services) implement persistence/integration ports.
- Dependencies MUST point inward: adapters → application → domain. Never the reverse.
- Wiring of adapters to ports MUST happen in a single composition root.

Rationale: keeps business rules testable without infrastructure and lets storage or
transport change without touching the core.

### II. Fully Documented Code

- Every public module, class, function, and method MUST have a docstring describing its
  purpose, parameters, return value, and raised exceptions where applicable.
- All function signatures MUST carry type hints.
- Ports MUST document the contract an adapter is expected to honor (inputs, outputs,
  error conditions).
- Comments explain *why*, not *what*; code that needs a *what* comment SHOULD be clarified
  instead.

Rationale: the architecture relies on explicit contracts between layers; undocumented
contracts are unenforceable.

### III. API Specification (OpenAPI)

- Every HTTP endpoint MUST be described in an OpenAPI specification, served via FastAPI's
  generated schema (`/openapi.json`) and interactive docs (`/docs` Swagger UI, `/redoc`).
- Each endpoint MUST declare a summary, description, tags, request model, response
  model(s), and documented error responses (status codes with schemas).
- Request and response bodies MUST use Pydantic models with field descriptions and
  examples; untyped `dict` payloads are not permitted at the API boundary.
- A change that alters an endpoint's contract MUST update its OpenAPI metadata in the
  same change.

Rationale: the API spec is the public contract for clients; it must never drift from the
implementation.

### IV. Unit Testing

- Every domain entity, value object, and application use case MUST have unit tests under
  `tests/unit/`, run with `pytest`.
- Unit tests MUST NOT touch real infrastructure (database, network, filesystem); outbound
  ports are replaced with in-memory fakes or test doubles.
- Each test MUST cover the success path and every documented error condition of the unit
  under test.
- The full unit test suite MUST pass before a change is merged.

Rationale: hexagonal architecture exists to make the core testable in isolation; unit tests
are how that guarantee is kept.

## Technology Constraints

- Language: Python >= 3.14, managed with `uv`.
- HTTP framework: FastAPI (inbound adapter only; never imported by domain or application).
- Testing: `pytest` (unit tests in `tests/unit/`, see Principle IV).
- New runtime dependencies MUST be justified in the feature plan.

## Development Workflow

- Every feature plan MUST pass the Constitution Check: layer placement of new code,
  documentation coverage, OpenAPI coverage of new or changed endpoints, and unit test
  coverage of new domain and application code.
- A user story is done only when its code is documented (Principle II) and its endpoints
  appear correctly in `/docs` (Principle III), and its unit tests pass (Principle IV).
- Code review MUST reject changes that introduce inward-pointing violations (e.g., domain
  importing FastAPI), undocumented public APIs, or untested domain/application code.

## Governance

- This constitution supersedes other project practices. Conflicts are resolved in its favor.
- Amendments are made via a change to this file that includes an updated Sync Impact Report,
  and propagate to dependent templates in `.specify/templates/`.
- Versioning follows semantic versioning: MAJOR for removing or redefining a principle,
  MINOR for adding a principle or materially expanding guidance, PATCH for clarifications.
- Compliance is checked in every plan's Constitution Check and in every code review. Any
  justified deviation MUST be recorded in the plan's Complexity Tracking table.

**Version**: 1.1.0 | **Ratified**: 2026-12-06 | **Last Amended**: 2026-12-06
