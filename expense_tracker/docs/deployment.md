# Deployment

## Docker Compose (SQLite)

```bash
cp .env.example .env     # set SECRET_KEY (python -c "import secrets; print(secrets.token_urlsafe(48))")
docker compose up --build
```

* `api` runs `alembic upgrade head` and then Uvicorn on port 8000 (health-checked at `/health`).
* `frontend` starts after the API is healthy and talks to it at `http://api:8000/api/v1`.
* The SQLite file lives in the `expense_data` volume.

## Docker Compose with PostgreSQL

Add to `.env`:

```
POSTGRES_PASSWORD=choose-a-strong-password
COMPOSE_DATABASE_URL=postgresql+psycopg://expense:choose-a-strong-password@db:5432/expense_tracker
```

Then:

```bash
docker compose --profile postgres up --build
```

If the API starts before PostgreSQL is ready, it exits and `restart: unless-stopped` retries.
To migrate existing data from SQLite, export with the CSV report or use a tool such as `pgloader`.

## Production checklist

* `ENVIRONMENT=production`, `DEBUG=false` (the app refuses anything else), a unique 32+ character `SECRET_KEY`.
* `ENABLE_DOCS=false` if the Swagger UI should not be public.
* Put a TLS-terminating reverse proxy in front of both services; set `CORS_ORIGINS` to the real frontend origin.
* Use PostgreSQL, back up its volume, and run `alembic upgrade head` on every release.
* Pin dependencies from `tested-versions.txt` if you need fully reproducible builds.
* Run several API workers if needed: `uvicorn app.main:app --workers 4`.

## Running without Docker

See the Quick start in the README. For a long-running process use a process manager (systemd, supervisor).
