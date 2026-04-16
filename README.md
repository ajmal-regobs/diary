# Diary API

FastAPI + Postgres diary service.

## Endpoints
- `POST /entries` — add an entry `{title, content}`
- `GET /entries` — list entries
- `DELETE /entries/{id}` — remove an entry
- `GET /health` — health check

## Env vars
- `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DATABASE`
