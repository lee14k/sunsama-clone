.PHONY: dev test fmt lint server client db

db:
	docker compose up -d db

server:
	cd server && uv run uvicorn app.main:app --reload --port 8000

client:
	cd client && pnpm dev

dev: db
	@echo "Run 'make server' and 'make client' in separate terminals"

test:
	cd server && uv run pytest
	cd client && pnpm test --run

fmt:
	cd server && uv run ruff format .
	cd client && pnpm format

lint:
	cd server && uv run ruff check .
	cd client && pnpm lint
