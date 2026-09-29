.PHONY: install dev test fmt lint server client db

install:
	cd client && pnpm install
	cd server && uv sync

db:
	docker compose up -d db

server:
	cd server && uv run uvicorn app.main:app --reload --port 8000

client:
	cd client && pnpm dev

dev: db
	@echo "Postgres is up. Run 'make server' and 'make client' in separate terminals"
	@echo "(first time: 'make install' to install client and server dependencies)"

test:
	cd server && uv run pytest
	cd client && pnpm test --run

fmt:
	cd server && uv run ruff format .
	cd client && pnpm format

lint:
	cd server && uv run ruff check .
	cd client && pnpm lint
