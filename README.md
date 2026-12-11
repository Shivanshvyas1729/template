# FastAPI Starter Template

A clean, modular, production-ready FastAPI starter you can reuse for **any** backend project.

## What's Included
* **Config (`app/config.py`)** — `.env` loading via `pydantic-settings`
* **App & Middleware (`app/main.py`)** — CORS, `lifespan`, `X-Request-ID` tracing, global error handler
* **Database Pool (`app/db.py`)** — Reusable `psycopg_pool` connection pool
* **Auth & RBAC (`app/middleware/auth.py`, `app/api/auth.py`)** — `bcrypt` hashing, JWT access + refresh tokens, `get_current_user`, `require_role`
* **Rate Limiter (`app/middleware/rate_limiter.py`)** — Atomic Redis Lua sliding-window limiter (per-IP & per-User)
* **Cache (`app/services/cache.py`)** — Redis cache with TTL + in-memory fallback
* **Example CRUD + Pagination (`app/api/items.py`)** — Ready-to-copy pattern for your own routes
* **Tests & CI (`tests/conftest.py`, `.github/workflows/ci.yml`)** — `TestClient` + mocked auth fixtures

## Quick Start
```bash
cp .env.example .env
uv sync
uv run pytest
uv run uvicorn app.main:app --reload
```

## How to Remove Anything Easily
Every feature is isolated so you can delete what you don't need:
* **Don't need Auth?** Delete `app/middleware/auth.py` & `app/api/auth.py`, remove `auth.router` from `app/main.py`.
* **Don't need Rate Limiting?** Delete `app/middleware/rate_limiter.py` and remove the `is_allowed_*` checks.
* **Don't need Caching?** Delete `app/services/cache.py`.
* **Don't need `items` example?** Delete `app/api/items.py` and remove `items.router` from `app/main.py`.
