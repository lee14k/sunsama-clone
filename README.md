# sunsama-clone

A personal Sunsama-style daily planner. See `docs/superpowers/specs/2026-05-09-sunsama-clone-design.md` for the design.

## Local development

```bash
make install   # client deps (pnpm) + server deps (uv)
make dev       # starts Postgres (Docker) and prints next steps
make server    # FastAPI with reload on :8000 (separate terminal)
make client    # Vite dev server on :5173 (separate terminal)
```

Copy `env.sample` to `server/.env` for local configuration. Server code lives in
`server/` (FastAPI + SQLAlchemy + Alembic, run via `uv`); client code lives in
`client/` (React + Vite, run via `pnpm`).

## Deploy (Railway)

1. Create a Railway project from this GitHub repo. The Dockerfile builder is
   auto-detected via `railway.json`; the image CMD runs migrations and starts
   the server.
2. Add the Postgres plugin, then on the app service add a variable reference to
   the plugin's `DATABASE_URL`. Its `postgresql://` URL works as-is — the app
   normalizes it to the asyncpg driver.
3. Set the remaining variables on the app service:
   - `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`
   - `ALLOWED_EMAIL=<your email>` (single-user allowlist; required in production)
   - `SESSION_SECRET` (generate with `openssl rand -hex 32`; required in production)
   - `APP_URL=https://<app>.up.railway.app`
   - `SECURE_COOKIES` is forced on automatically on Railway; no need to set it.
4. In the Google Cloud OAuth client, add the authorized redirect URI
   `https://<app>.up.railway.app/auth/google/callback` (the server builds the
   callback from the request's own base URL, so it must match your app domain
   exactly).

Railway health-checks `/api/v1/health`, and Alembic migrations run
automatically at container boot before uvicorn starts. Misconfiguration
(dev secret, missing allowlist, localhost URLs) fails the boot with a clear
error instead of deploying broken.
