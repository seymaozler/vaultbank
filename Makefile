.PHONY: build up down logs restart psql migrate makemigrations

build:
	docker compose -f local.yml up -d --build

up:
	docker compose -f local.yml up -d

down:
	docker compose -f local.yml down

logs:
	docker compose -f local.yml logs -f

restart:
	docker compose -f local.yml restart api

psql:
	docker compose -f local.yml exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

migrate:
	docker compose -f local.yml exec api alembic upgrade head

makemigrations:
	docker compose -f local.yml exec api alembic revision --autogenerate -m "$(name)"
