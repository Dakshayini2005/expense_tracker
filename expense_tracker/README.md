# Personal Expense Tracker

A production-style personal finance application built with **FastAPI**, **SQLAlchemy**, **Streamlit**
and **Pandas/Plotly**. Track income and expenses, set monthly budgets, analyse spending and export
reports — all in Indian Rupees (₹) with Indian number formatting.

It is built the way a professional team would build it: layered architecture, repository pattern,
Pydantic validation, Alembic migrations, JWT authentication with Argon2 password hashing, centralized
error handling, an automated test-suite, Docker support and CI.

## Features

| Area | What you can do |
|---|---|
| Accounts | Register, log in/out, secure JWT sessions, strict per-user data isolation |
| Transactions | Add, edit, delete, search; filter by date range, category, type and payment method; sort and paginate |
| Categories | 10 expense + 6 income defaults per user, custom categories, deletion blocked while in use |
| Budgets | Overall and per-category monthly budgets, remaining amount, utilization %, overspend alerts |
| Dashboard | Income, expenses, balance, savings, top category, monthly chart, category pie, recent transactions, budget chart |
| Analytics | Category breakdown, income vs expenses, savings trend, daily/weekly/monthly summaries |
| Reports | CSV export; Excel workbook with summary, transactions, category-wise and monthly sheets |

## Quick start (local)

Requires **Python 3.12+**.

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements-dev.txt

# 3. Configure environment variables
cp .env.example .env                 # Windows: copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
#    -> paste the output as SECRET_KEY in .env

# 4. Create the database
alembic upgrade head
python -m scripts.check_setup        # optional sanity check

# 5. (optional) load demo data: user "demo" / password "Demo@12345"
python -m scripts.seed_demo_data

# 6. Start the API (terminal 1)
uvicorn app.main:app --reload

# 7. Start the UI (terminal 2, same virtual environment)
streamlit run frontend/app.py
```

* UI: <http://localhost:8501>
* API docs (Swagger UI): <http://localhost:8000/docs>
* Health check: <http://localhost:8000/health>

## Running the tests and quality checks

```bash
pytest                               # all tests
pytest --cov=app --cov-report=term-missing
ruff check .                         # lint
ruff format .                        # format
```

The suite (unit + integration + frontend) uses an in-memory SQLite database, so it never touches
your real data. It covers calculations, validation, API behaviour, authentication, per-user
isolation, database constraints, migrations (including a drift check) and the Streamlit pages.

## Docker

```bash
cp .env.example .env                 # then set a real SECRET_KEY
docker compose up --build
```

Opens the UI on port 8501 and the API on 8000. SQLite data persists in a Docker volume.
PostgreSQL and production notes are in [docs/deployment.md](docs/deployment.md).

## Project structure

```
app/
  main.py               application factory
  core/                 config, database, security, logging, exceptions, error handlers
  models/               SQLAlchemy tables
  schemas/              Pydantic request/response models
  repositories/         all database queries
  services/             business rules and calculations
  api/v1/               routers, dependencies, endpoints
  utils/                date and export helpers
frontend/               Streamlit UI (talks to the API over HTTP only)
migrations/             Alembic migrations
tests/                  unit, integration and frontend tests
scripts/                check_setup.py, seed_demo_data.py
docs/                   architecture, database, security, deployment
```

## Architecture in one picture

```
Streamlit  --HTTP+JWT-->  API endpoint --> Service --> Repository --> Database
 (frontend/)               (no logic)     (rules,       (queries)
                                           calculations)
```

Endpoints never contain business logic, services never build SQL, repositories never make
decisions, and the frontend never touches the database. Details: [docs/architecture.md](docs/architecture.md).

## Key design decisions

* **Exact money.** Amounts are `Decimal` in Python/Pydantic and `NUMERIC(12,2)` in the database,
  serialized as strings in JSON. Analytics convert to integer paise before aggregating, so totals
  never suffer floating-point error (important because SQLite has no true decimal type).
* **Integrity in the database, not only in code.** Check constraints, foreign keys
  (`ON DELETE RESTRICT` for categories in use) and partial unique indexes (one overall budget per
  month) back up the service-level checks. SQLite foreign keys are switched on explicitly.
* **Security by default.** Argon2 hashes, JWT with expiry, identical responses for unknown users
  and wrong passwords, cross-user access answers `404` (never reveals that a record exists),
  CSV/Excel formula-injection neutralised, no sensitive data in logs.
* **One consistent error format** for every failure: `{"error": {"code", "message", "details"}}`.
* **SQLite today, PostgreSQL tomorrow** by changing `DATABASE_URL`; no business logic changes.

## API overview (`/api/v1`)

| Group | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Transactions | `POST/GET /transactions`, `GET/PUT/DELETE /transactions/{id}` |
| Categories | `POST/GET /categories`, `PUT/DELETE /categories/{id}` |
| Budgets | `POST/GET /budgets`, `PUT/DELETE /budgets/{id}` |
| Analytics | `GET /analytics/summary`, `/monthly`, `/categories`, `/savings`, `/periodic` |
| Reports | `GET /reports/export/csv`, `GET /reports/export/excel` |
| Health | `GET /health` |

Interactive documentation with request/response schemas is served at `/docs`.

## Configuration

All settings come from environment variables (see [.env.example](.env.example)). `SECRET_KEY` has no
default on purpose: the app refuses to start without one. In `production` the app also refuses to
start with `DEBUG=true` or a placeholder secret.

`tested-versions.txt` lists the exact package versions this project was tested with.

## Possible next steps

Refresh tokens and login rate-limiting, recurring transactions, multi-currency support,
receipt attachments, a React frontend (the API is already frontend-agnostic).
