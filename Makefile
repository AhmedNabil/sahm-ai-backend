.PHONY: help install dev prod test lint format clean docker-up docker-down docker-logs migrate migrate-create migrate-rollback monitoring voice-agent

help:
	@echo "Available commands:"
	@echo "  make install          - Install dependencies"
	@echo "  make dev              - Run development server"
	@echo "  make prod             - Run production server"
	@echo "  make voice-agent      - Run LiveKit voice agent worker"
	@echo "  make test             - Run tests"
	@echo "  make lint             - Run linter"
	@echo "  make format           - Format code"
	@echo "  make clean            - Clean cache files"
	@echo "  make docker-up        - Start all Docker services"
	@echo "  make docker-down      - Stop all Docker services"
	@echo "  make docker-logs      - View Docker logs"
	@echo "  make monitoring       - Start monitoring stack only"
	@echo "  make migrate          - Apply database migrations"
	@echo "  make migrate-create   - Create new migration"
	@echo "  make migrate-rollback - Rollback last migration"

install:
	pip install --upgrade pip
	pip install -e .

dev:
	python -m uvicorn src.main:app --reload --port 8000

prod:
	python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4

# Voice Agent commands
voice-agent:
	@echo "🎤 Starting LiveKit Voice Agent Worker..."
	@echo "Make sure LiveKit server is running!"
	@echo "Local: docker run --rm -p 7880:7880 -e LIVEKIT_KEYS=\"devkey: secret\" livekit/livekit-server"
	python voice_agent_worker.py dev

voice-agent-prod:
	python voice_agent_worker.py start

test:
	pytest

test-cov:
	pytest --cov=src --cov-report=html --cov-report=term

lint:
	ruff check src/

format:
	ruff format src/

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov

# Docker commands
docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-down-volumes:
	docker-compose down -v

docker-logs:
	docker-compose logs -f

docker-rebuild:
	docker-compose up -d --build

# Start only monitoring services
monitoring:
	docker-compose up -d prometheus grafana cadvisor

# Database migrations
migrate:
	alembic upgrade head

migrate-create:
	@read -p "Enter migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

migrate-rollback:
	alembic downgrade -1

migrate-history:
	alembic history

migrate-current:
	alembic current

# Database commands
db-shell:
	docker exec -it ai-agents-postgres psql -U user -d ai_agents_db

# Monitoring URLs
show-urls:
	@echo "Application URLs:"
	@echo "  API:        http://localhost:8000"
	@echo "  API Docs:   http://localhost:8000/docs"
	@echo "  Metrics:    http://localhost:8000/metrics"
	@echo "  Prometheus: http://localhost:9090"
	@echo "  Grafana:    http://localhost:3000 (admin/admin)"
	@echo "  PGAdmin:    http://localhost:5050 (admin@admin.com/password)"
	@echo "  cAdvisor:   http://localhost:8080"

# Test monitoring and logging
test-monitoring:
	@echo "🚀 Testing Monitoring & Logging..."
	@echo ""
	@echo "Generating traffic..."
	@for i in {1..50}; do curl -s http://localhost:8000/ > /dev/null; done
	@for i in {1..50}; do curl -s http://localhost:8000/api/v1/health > /dev/null; done
	@echo "✅ Generated 100 requests"
	@echo ""
	@echo "Check results:"
	@echo "  Metrics:     curl http://localhost:8000/metrics"
	@echo "  Prometheus:  http://localhost:9090"
	@echo "  Grafana:     http://localhost:3000 (admin/admin)"
