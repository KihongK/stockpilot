.PHONY: up down dev build migrate seed logs clean test-backend test-frontend lint format

up:
	docker compose up -d

down:
	docker compose down

dev:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up

build:
	docker compose build

migrate:
	cd backend && uv run alembic upgrade head

seed:
	uv run python scripts/seed_stocks.py

logs:
	docker compose logs -f

clean:
	docker compose down -v

test-backend:
	cd backend && uv run pytest

test-frontend:
	cd frontend && pnpm test

lint:
	cd backend && uv run ruff check . && cd ../frontend && pnpm lint

format:
	cd backend && uv run ruff format .
