# Architecture

## Layers and responsibilities

| Layer | Location | Responsibility | Must not |
|---|---|---|---|
| Presentation | `frontend/` | Render UI, collect input, call the API through `api_client.py` | Import from `app/`, touch the database |
| API | `app/api/v1/` | Routing, authentication dependency, HTTP status codes, response models | Contain business logic |
| Services | `app/services/` | Business rules, calculations, orchestration, transactions (commit/rollback) | Write SQL, know about HTTP |
| Repositories | `app/repositories/` | Every database query | Make business decisions |
| Models | `app/models/` | Table definitions, relationships, constraints | Contain queries |
| Schemas | `app/schemas/` | Validate input, shape output | Touch the database |
| Core | `app/core/` | Settings, engine/session, security, logging, exceptions | Contain business logic |

Dependencies point one way: **API -> Services -> Repositories -> Models**. Repositories and services are
wired together per request in `app/api/v1/deps.py` (FastAPI dependency injection), which also makes it easy to
substitute fakes in tests.

## Request lifecycle

1. The client sends `Authorization: Bearer <JWT>`.
2. `get_current_user` decodes the token and loads the user (401 otherwise).
3. The endpoint validates the body/query with a Pydantic schema (422 otherwise).
4. The endpoint calls one service method with `user.id` — every query is filtered by that id.
5. The service applies rules, uses repositories, commits once, and raises `AppError` subclasses on failure.
6. `error_handlers.py` converts every error into `{"error": {"code", "message", "details"}}`.

## Database transactions

Repositories `flush` (so ids exist) but never commit. A service commits once at the end of an operation, so
multi-step operations are atomic — for example registration creates the user *and* 16 default categories in one
transaction. On error the session is rolled back by the `get_db` dependency.

## Money handling

* Python/Pydantic: `Decimal`. JSON: strings (`"1234.50"`). Database: `NUMERIC(12,2)`.
* SQLite stores numerics as floats internally, so the code never relies on SQL `SUM` for money: repositories return
  rows and services add `Decimal` values (budgets) or integer paise (analytics, via Pandas).

## Frontend/backend boundary

The frontend uses only `frontend/api_client.py` (plain HTTP). It keeps the JWT in `st.session_state`; logging out or
an expired token (401) clears it and returns to the login screen.

## SOLID/DRY notes

* Single responsibility per layer and per service.
* Services depend on repository abstractions injected at construction time (dependency inversion).
* Shared behaviour lives once: `BaseRepository`, `TimestampMixin`, the error handlers, `validate_category_matches_type`.
