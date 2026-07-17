# Stampit — Backend

Turn a photo into a collectible postage stamp. FastAPI + Postgres (Supabase),
async SQLAlchemy, Alembic, layered architecture.

## Architecture

Strict downward-only imports: **entities → services → features → api**

| Layer | Path | Responsibility |
|---|---|---|
| entities | `src/stampit/entities` | ORM models + enums. No internal imports. |
| services | `src/stampit/services` | config, db, security, google auth, storage, email, repositories. |
| features | `src/stampit/features` | use-case services + Pydantic schemas, per domain. |
| api | `src/stampit/api` | FastAPI routers + dependency injection wiring. |

## Quickstart

```bash
uv sync                       # install deps into .venv
cp .env.example .env          # fill in real values
uv run alembic upgrade head   # apply migrations
uv run uvicorn stampit.api.main:app --reload
```

Docs at http://localhost:8000/docs

## Deploy targets (all free tier)

- Backend: Oracle Cloud free tier
- DB + storage: Supabase (1 GB — images stored as WebP)
- Frontend: Cloudflare Pages
