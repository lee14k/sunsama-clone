# syntax=docker/dockerfile:1.7

# Stage 1: build the client
FROM node:22-alpine AS client-build
RUN corepack enable
WORKDIR /app/client
COPY client/package.json client/pnpm-lock.yaml* ./
RUN pnpm install --frozen-lockfile --config.approve-builds=*
COPY client/ ./
RUN pnpm build

# Stage 2: server runtime
FROM python:3.12-slim AS server
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:${PATH}"

WORKDIR /app/server
COPY server/pyproject.toml server/uv.lock* ./
RUN uv sync --frozen --no-dev || uv sync --no-dev
COPY server/ ./

WORKDIR /app
COPY --from=client-build /app/client/dist ./client/dist

WORKDIR /app/server
EXPOSE 8000
CMD ["sh", "-c", "uv run alembic upgrade head && uv run uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
