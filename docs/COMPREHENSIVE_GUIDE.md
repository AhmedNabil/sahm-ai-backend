# AI Agents Service - Comprehensive Guide

**Production-Ready FastAPI Microservice with Advanced Features**

> Complete implementation of Phases 1-3 improvements including authentication, monitoring, caching, and security features.

---

## 📋 Table of Contents

1. [Quick Start](#quick-start)
2. [Architecture Overview](#architecture-overview)
3. [Features Implemented](#features-implemented)
4. [Authentication & Security](#authentication--security)
5. [API Endpoints](#api-endpoints)
6. [Monitoring & Observability](#monitoring--observability)
7. [Development Guide](#development-guide)
8. [Testing](#testing)
9. [Deployment](#deployment)

---

## 🚀 Quick Start

### Prerequisites

- Python 3.13+
- Docker & Docker Compose
- PostgreSQL 16+
- Redis 7+

### Setup

```bash
# 1. Clone and navigate
cd apps/ai-agents

# 2. Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 3. Install dependencies
uv sync

# 4. Start infrastructure
docker-compose up -d

# 5. Run migrations
uv run alembic upgrade head

# 6. Start server
uv run uvicorn src.main:app --reload
```

### Quick Test

```bash
# Register user
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"SecurePass123!","full_name":"Test User"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=test@example.com&password=SecurePass123!&grant_type=password"
```

---

## 🏗️ Architecture Overview

### Clean Architecture Layers

```
┌─────────────────────────────────────┐
│         API Layer (FastAPI)         │  ← HTTP Requests
├─────────────────────────────────────┤
│       Service Layer (Business)      │  ← Orchestration
├─────────────────────────────────────┤
│      Domain Layer (Entities)        │  ← Business Logic
├─────────────────────────────────────┤
│   Infrastructure (DB, Cache, etc)   │  ← Technical Details
└─────────────────────────────────────┘
```

### Project Structure

```
src/
├── api/v1/endpoints/      # API endpoints (agents, auth, tasks, health)
├── core/                  # Core infrastructure (config, logging, metrics)
├── models/                # Domain & ORM models
│   ├── domain.py         # Rich domain entities
│   ├── agent_orm.py      # Database ORM models
│   ├── user.py           # User model
│   └── api_key.py        # API key model
├── infrastructure/        # External concerns (DB, cache, LLM)
├── services/             # Business logic
├── schemas/              # API schemas (Pydantic)
├── utils/                # Utilities (auth, sanitization)
└── agents/               # LangGraph agent workflows
```

---

## ✨ Features Implemented

### Phase 1: Critical Infrastructure ✅

| Feature                    | Status | Description                         |
| -------------------------- | ------ | ----------------------------------- |
| **Redis Caching**          | ✅     | Async Redis with JSON serialization |
| **Celery Tasks**           | ✅     | Background job processing           |
| **Per-User Rate Limiting** | ✅     | User-based + IP-based rate limits   |
| **Load Testing**           | ✅     | Locust setup with scenarios         |

### Phase 2: Production Readiness ✅

| Feature              | Status | Description                    |
| -------------------- | ------ | ------------------------------ |
| **Circuit Breakers** | ✅     | Failsafe for external services |
| **Database Indexes** | ✅     | Performance optimization       |
| **Audit Logging**    | ✅     | Track all important actions    |
| **API Keys**         | ✅     | Token-based authentication     |
| **E2E Tests**        | ✅     | Full integration testing       |

### Phase 3: Security & Observability ✅

| Feature             | Status | Description                |
| ------------------- | ------ | -------------------------- |
| **OpenTelemetry**   | ✅     | Distributed tracing        |
| **Feature Flags**   | ✅     | Dynamic feature control    |
| **Request Signing** | ✅     | Cryptographic verification |
| **Honeypots**       | ✅     | Attack detection & logging |

---

## 🔐 Authentication & Security

### Dual Authentication System

The service supports **two authentication methods**:

1. **JWT Tokens** (for users)
2. **API Keys** (for services/integrations)

### JWT Authentication

```bash
# 1. Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123!",
    "full_name": "John Doe"
  }'

# 2. Login (get token)
curl -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=user@example.com&password=SecurePass123!&grant_type=password"

# Response: {"access_token": "eyJhbGci...", "token_type": "bearer"}

# 3. Use token
curl -H "Authorization: Bearer eyJhbGci..." \
  http://localhost:8000/api/v1/agents
```

### API Key Authentication

```bash
# 1. Create API key (requires JWT first)
curl -X POST http://localhost:8000/api/v1/auth/api-keys \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d "name=My API Key&expires_in_days=90"

# Response: {"api_key": "sk_live_abc123...", "prefix": "sk_live"}

# 2. Use API key
curl -H "X-API-Key: sk_live_abc123..." \
  http://localhost:8000/api/v1/agents
```

### Security Features

- ✅ **Password Hashing**: Bcrypt with salt
- ✅ **JWT Tokens**: HS256 algorithm, configurable expiry
- ✅ **API Keys**: SHA-256 hashed, prefix for identification
- ✅ **Rate Limiting**: Per-user/IP limits
- ✅ **Audit Logging**: Track all authenticated actions
- ✅ **Honeypots**: Detect malicious requests

---

## 📡 API Endpoints

### Authentication

| Method | Endpoint                     | Auth Required | Description       |
| ------ | ---------------------------- | ------------- | ----------------- |
| POST   | `/api/v1/auth/register`      | ❌            | Register new user |
| POST   | `/api/v1/auth/login`         | ❌            | Login (get JWT)   |
| GET    | `/api/v1/auth/me`            | ✅            | Get current user  |
| POST   | `/api/v1/auth/api-keys`      | ✅            | Create API key    |
| GET    | `/api/v1/auth/api-keys`      | ✅            | List API keys     |
| DELETE | `/api/v1/auth/api-keys/{id}` | ✅            | Delete API key    |

### Agents

| Method | Endpoint                   | Auth Required | Description       |
| ------ | -------------------------- | ------------- | ----------------- |
| GET    | `/api/v1/agents`           | ✅            | List all agents   |
| POST   | `/api/v1/agents`           | ✅            | Create agent      |
| GET    | `/api/v1/agents/{id}`      | ✅            | Get agent details |
| PUT    | `/api/v1/agents/{id}`      | ✅            | Update agent      |
| DELETE | `/api/v1/agents/{id}`      | ✅            | Delete agent      |
| POST   | `/api/v1/agents/{id}/chat` | ✅            | Chat with agent   |

### Tasks

| Method | Endpoint                     | Auth Required | Description           |
| ------ | ---------------------------- | ------------- | --------------------- |
| GET    | `/api/v1/tasks`              | ✅            | List all tasks        |
| POST   | `/api/v1/tasks`              | ✅            | Create task           |
| GET    | `/api/v1/tasks/{id}`         | ✅            | Get task details      |
| PUT    | `/api/v1/tasks/{id}`         | ✅            | Update task           |
| DELETE | `/api/v1/tasks/{id}`         | ✅            | Delete task           |
| POST   | `/api/v1/tasks/{id}/execute` | ✅            | Execute task workflow |

### Health & Monitoring

| Method | Endpoint         | Auth Required | Description           |
| ------ | ---------------- | ------------- | --------------------- |
| GET    | `/health`        | ❌            | Basic health check    |
| GET    | `/api/v1/health` | ❌            | Detailed health check |
| GET    | `/metrics`       | ❌            | Prometheus metrics    |
| GET    | `/`              | ❌            | Service info          |

---

## 📊 Monitoring & Observability

### Stack

- **Prometheus**: Metrics collection
- **Grafana**: Visualization dashboards
- **OpenTelemetry**: Distributed tracing
- **Structured Logging**: JSON logs with context

### Access Dashboards

```bash
# Prometheus
http://localhost:9090

# Grafana (admin/admin)
http://localhost:3000

# PgAdmin (admin@admin.com/admin)
http://localhost:5050
```

### Key Metrics

```python
# HTTP Requests
http_requests_total
http_request_duration_seconds

# Database
db_connection_pool_size
db_query_duration_seconds

# Business Metrics
agents_total
tasks_completed_total
llm_calls_total
```

### Audit Logging

All authenticated actions are logged:

```sql
SELECT * FROM audit_logs
WHERE user_id = 1
ORDER BY created_at DESC;
```

Logs include:

- User ID
- Action performed
- Resource accessed
- Request metadata (IP, user agent)
- Timestamp

---

## 🛠️ Development Guide

### Environment Setup

```bash
# Copy example env
cp .env.example .env

# Edit configuration
vim .env
```

### Database Migrations

```bash
# Create migration
uv run alembic revision -m "description"

# Apply migrations
uv run alembic upgrade head

# Rollback
uv run alembic downgrade -1

# Show current version
uv run alembic current
```

### Code Quality

```bash
# Format code
uv run ruff format .

# Lint
uv run ruff check . --fix

# Type check
uv run mypy src/
```

---

## 🧪 Testing

### Run Tests

```bash
# All tests
uv run pytest

# With coverage
uv run pytest --cov=src --cov-report=html

# Specific test file
uv run pytest tests/test_agents.py

# E2E tests only
uv run pytest tests/e2e/

# Verbose output
uv run pytest -v -s
```

### Coverage Report

```bash
# Generate HTML report
uv run pytest --cov=src --cov-report=html

# Open in browser
open htmlcov/index.html
```

### Load Testing

```bash
# Install locust
pip install locust

# Run load test
locust -f tests/load/locustfile.py --host=http://localhost:8000
```

---

## 🚢 Deployment

### Docker Compose (Development)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f ai-agents

# Stop services
docker-compose down
```

### Docker Build

```bash
# Build image
docker build -t ai-agents:latest .

# Run container
docker run -p 8000:8000 --env-file .env ai-agents:latest
```

### Environment Variables

Required:

- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `JWT_SECRET_KEY`: Secret for JWT signing
- `OPENAI_API_KEY`: OpenAI API key

Optional:

- `ENVIRONMENT`: development/production
- `LOG_LEVEL`: debug/info/warning/error
- `OTEL_ENABLED`: Enable OpenTelemetry

---

## 📚 Additional Resources

- **API Documentation**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

---

## 🔧 Troubleshooting

### Database Connection Issues

```bash
# Check PostgreSQL is running
docker ps | grep postgres

# Check logs
docker-compose logs postgres

# Reset database
docker-compose down -v
docker-compose up -d postgres
uv run alembic upgrade head
```

### Redis Connection Issues

```bash
# Check Redis is running
docker ps | grep redis

# Test connection
docker exec -it ai-agents-redis redis-cli ping
```

### Migration Issues

```bash
# Check current version
uv run alembic current

# Show history
uv run alembic history

# Force stamp (if needed)
uv run alembic stamp head
```

---

## 📝 License

MIT License - See LICENSE file for details.

---

## 👥 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.
