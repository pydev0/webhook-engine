
.PHONY: up down build logs test migrate shell

up:
	docker-compose up -d

down:
	docker-compose down

build:
	docker-compose build

logs:
	docker-compose logs -f

test:
	docker-compose exec api pytest --cov=app --cov-report=term-missing tests/

migrate:
	docker-compose exec api alembic upgrade head

migration:
	docker-compose exec api alembic revision --autogenerate -m "$(msg)"

shell:
	docker-compose exec api python -c "import IPython; IPython.start_ipython()" 2>/dev/null || docker-compose exec api python

fmt:
	docker-compose exec api ruff format app/ tests/
	docker-compose exec api ruff check --fix app/ tests/
