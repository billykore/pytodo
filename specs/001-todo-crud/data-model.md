# Data Model: Personal Todo List Management

**Feature**: [spec.md](./spec.md) | **Date**: 2026-12-06

## Entity: Todo (domain)

| Field         | Type               | Required | Rules                                                                 |
|---------------|--------------------|----------|-----------------------------------------------------------------------|
| `id`          | integer            | yes      | Assigned by storage on create; unique; immutable.                    |
| `title`       | string             | yes      | Trimmed of leading/trailing whitespace; 1–200 characters after trim. |
| `description` | string or null     | no       | Up to 2,000 characters; `null` means no description.                 |
| `completed`   | boolean            | yes      | `false` on create.                                                    |
| `created_at`  | datetime (Asia/Jakarta) | yes | Set once on create; immutable. Returned with `+07:00` offset.       |
| `updated_at`  | datetime (Asia/Jakarta) | yes | Equals `created_at` on create; refreshed only when an update changes at least one field value (a no-change update leaves it untouched). |

Duplicate titles are allowed (spec edge cases).

### Validation errors (domain)

- Empty/whitespace-only title → `TodoValidationError(field="title", ...)`
- Title > 200 chars → `TodoValidationError(field="title", ...)`
- Description > 2,000 chars → `TodoValidationError(field="description", ...)`
- Unknown `id` on get/update/delete → `TodoNotFoundError(todo_id)`

### State transitions

```text
not completed ──(update completed=true)──▶ completed
completed     ──(update completed=false)─▶ not completed
any           ──(delete)─────────────────▶ removed (permanent)
```

No other states. Updating a completed todo's title/description is allowed.

### Ordering

The list is ordered by `created_at` descending, then `id` descending (tie-break for todos created
in the same instant).

## Port: TodoRepository (application → outbound)

| Operation               | Input                       | Output             | Errors              |
|-------------------------|-----------------------------|--------------------|---------------------|
| `add(todo)`             | new Todo without `id`       | Todo with `id`     | —                   |
| `get(todo_id)`          | integer                     | Todo or `None`     | —                   |
| `list()`                | —                           | list of Todo, newest first | —           |
| `update(todo)`          | Todo with `id`              | updated Todo       | —                   |
| `delete(todo_id)`       | integer                     | `True` if removed, `False` if absent | — |

The repository is persistence-only: "not found" decisions and validation belong to the
application service, which raises the domain errors above.

## Storage mapping (SQLite, outbound adapter only)

Table `todos`:

| Column        | SQL type        | Constraints                    |
|---------------|-----------------|--------------------------------|
| `id`          | INTEGER         | PRIMARY KEY, autoincrement     |
| `title`       | VARCHAR(200)    | NOT NULL                       |
| `description` | VARCHAR(2000)   | NULL                           |
| `completed`   | BOOLEAN         | NOT NULL, default false        |
| `created_at`  | DATETIME        | NOT NULL (naive UTC; converted to Asia/Jakarta on read) |
| `updated_at`  | DATETIME        | NOT NULL (naive UTC; converted to Asia/Jakarta on read) |

Index on `created_at` is unnecessary at ≤ ~1,000 rows.
