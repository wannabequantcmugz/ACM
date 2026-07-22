.PHONY: help up down migrate test lint typecheck build logs

help:
	@echo "ACM Development Commands"
	@echo "  make up        — Start all services (db, cache, api)"
	@echo "  make down      — Stop all services"
	@echo "  make migrate   — Run Alembic migrations"
	@echo "  make test      — Run test suite"
	@echo "  make lint      — Run Ruff linter"
	@echo "  make typecheck — Run Pyright type checker"
	@echo "  make build     — Build Docker images"
	@echo "  make logs      — Tail API logs"

up:
	docker compose up -d

down:
	docker compose down

migrate:
	docker compose --profile migrate run --rm migrate

test:
	docker compose run --rm api pytest

lint:
	docker compose run --rm api ruff check .

typecheck:
	docker compose run --rm api pyright

build:
	docker compose build

logs:
	docker compose logs -f api
