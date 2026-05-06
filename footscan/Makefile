# ============================================================
# FootScan — Makefile
# Common commands for development
# ============================================================

.PHONY: help build up down logs shell test migrate createsuperuser

help:
	@echo "FootScan Platform — Available Commands"
	@echo ""
	@echo "  make build          Build all Docker images"
	@echo "  make up             Start all services"
	@echo "  make down           Stop all services"
	@echo "  make logs           Tail logs from all services"
	@echo "  make shell          Open Django shell"
	@echo "  make bash           Open bash in django container"
	@echo "  make test           Run full test suite"
	@echo "  make test-fast      Run tests without coverage"
	@echo "  make migrate        Run Django migrations"
	@echo "  make makemigrations Create new migrations"
	@echo "  make superuser      Create Django superuser"
	@echo "  make lint           Run flake8 + black + isort"
	@echo "  make format         Auto-format code"
	@echo "  make db-reset       Drop and recreate database"

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "✅ Services started"
	@echo "   API:     http://localhost/api/v1/"
	@echo "   Flower:  http://localhost:5555"
	@echo "   MinIO:   http://localhost:9001"
	@echo "   MailHog: http://localhost:8025"

down:
	docker-compose down

logs:
	docker-compose logs -f django celery_worker

shell:
	docker-compose exec django python manage.py shell_plus

bash:
	docker-compose exec django bash

test:
	docker-compose exec django pytest --tb=short -v

test-fast:
	docker-compose exec django pytest --no-cov -x

test-coverage:
	docker-compose exec django pytest --cov-report=html
	@echo "Coverage report: backend/htmlcov/index.html"

migrate:
	docker-compose exec django python manage.py migrate

makemigrations:
	docker-compose exec django python manage.py makemigrations

superuser:
	docker-compose exec django python manage.py createsuperuser

lint:
	docker-compose exec django flake8 .
	docker-compose exec django black --check .
	docker-compose exec django isort --check-only .

format:
	docker-compose exec django black .
	docker-compose exec django isort .

db-reset:
	docker-compose down -v
	docker-compose up -d postgres
	sleep 5
	docker-compose up -d
	@echo "⚠️  Database reset complete"

worker-scale:
	docker-compose up -d --scale celery_worker=3
	@echo "✅ Celery workers scaled to 3"