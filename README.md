# AI Agents Service 🤖

**Production-Ready FastAPI Microservice** for AI Agent Orchestration with LangGraph

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> Complete implementation of enterprise-grade features including dual authentication, monitoring, caching, security, and observability.

---

## ✨ Highlights

- 🔐 **Dual Authentication**: JWT tokens + API keys
- 📊 **Full Observability**: Prometheus, Grafana, OpenTelemetry
- 🚀 **High Performance**: Redis caching, async/await, connection pooling
- 🛡️ **Security First**: Rate limiting, audit logs, honeypots, request signing
- 🧪 **Well Tested**: Unit tests, E2E tests, load testing
- 📦 **Production Ready**: Docker, migrations, monitoring, error tracking

## 🚀 Key Features

### Core Infrastructure

- **FastAPI Framework** - Modern, fast, async-first web framework
- **SQLModel + PostgreSQL** - Type-safe ORM with async support
- **Alembic Migrations** - Version-controlled database schema
- **Docker Compose** - Complete development environment

### Authentication & Security

- **Dual Auth System** - JWT tokens for users, API keys for services
- **Password Hashing** - Bcrypt with salt
- **API Key Management** - Create, list, revoke keys
- **Audit Logging** - Track all authenticated actions
- **Rate Limiting** - Per-user and per-IP limits
- **Honeypots** - Detect and log malicious requests

### Performance & Scalability

- **Redis Caching** - Async caching layer with TTL
- **Celery Tasks** - Background job processing
- **Database Indexes** - Optimized queries
- **Connection Pooling** - Efficient resource usage
- **Circuit Breakers** - Failsafe for external services

### Monitoring & Observability

- **Prometheus Metrics** - HTTP, DB, business metrics
- **Grafana Dashboards** - Pre-configured visualizations
- **OpenTelemetry** - Distributed tracing
- **Structured Logging** - JSON logs with context
- **Health Checks** - Service status monitoring

### Advanced Features

- **Feature Flags** - Dynamic feature control
- **Request Signing** - Cryptographic verification
- **LangGraph Integration** - AI agent workflows
- **Event Sourcing** - Domain event tracking

## 📋 Prerequisites

- Python 3.13+
- PostgreSQL 16+
- Docker & Docker Compose (optional)

## 🛠️ Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd apps/ai-agents
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows
```

---

## 📋 Quick Start

### Prerequisites

- Python 3.13+
- Docker & Docker Compose
- [uv](https://docs.astral.sh/uv/) - Fast Python package installer

### 🚀 One-Command Setup (EASIEST!)

```bash
# Install dependencies, start Docker, run migrations, and start server - ALL IN ONE!
npm run ai-agents:setup

# OR if dependencies already installed, just start everything:
npm run ai-agents:dev
```

### Manual Installation (Step by Step)

```bash
# 1. Install dependencies with uv
uv sync

# 2. Start services (PostgreSQL, Redis, Prometheus, Grafana)
docker-compose up -d

# 3. Run database migrations (IMPORTANT!)
npm run ai-agents:migrate

# 4. Start development server
npm run ai-agents:serve
```

### Available NPM Scripts

```bash
# 🎯 Quick Start Commands (RECOMMENDED)
npm run ai-agents:setup                # Complete setup: install + docker + migrate + serve (FIRST TIME)
npm run ai-agents:dev                  # Quick start: docker + migrate + serve (DAILY USE)

# 📦 Database Migrations
npm run ai-agents:migrate              # Run all pending migrations
npm run ai-agents:migrate:create       # Create new migration
npm run ai-agents:migrate:rollback     # Rollback last migration

# 🔥 Development Servers
npm run ai-agents:serve                # Start dev server with auto-reload (runs migrations first)
npm run ai-agents:serve:prod           # Start production server (runs migrations first)
npm run ai-agents:start                # Start using startup script

# 🧪 Testing
npm run ai-agents:test                 # Run all tests
npm run ai-agents:test:watch           # Run tests in watch mode
npm run ai-agents:test:cov             # Run tests with coverage

# ✨ Code Quality
npm run ai-agents:lint                 # Lint the code
npm run ai-agents:format               # Format the code

# 🐳 Docker
npm run ai-agents:docker:up            # Start Docker services
npm run ai-agents:docker:down          # Stop Docker services
npm run ai-agents:docker:logs          # View Docker logs
```

### Authentication Quick Start

**Option 1: JWT Token (for users)**

```bash
# Register user
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"securepass123"}'

# Login to get token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"securepass123"}'

# Use token
curl -X GET http://localhost:8000/api/v1/agents \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Option 2: API Key (for services)**

```bash
# Create API key (requires JWT token first)
curl -X POST http://localhost:8000/api/v1/auth/api-keys \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"My Service Key","expires_in_days":90}'

# Use API key
curl -X GET http://localhost:8000/api/v1/agents \
  -H "X-API-Key: YOUR_API_KEY"
```

### Environment Variables

Create a `.env` file:

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/ai_agents
SYNC_DATABASE_URL=postgresql://user:password@localhost:5432/ai_agents

# Redis
REDIS_URL=redis://localhost:6379/0

# Authentication
SECRET_KEY=your-secret-key-here-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# OpenAI (optional)
OPENAI_API_KEY=your-openai-key

# Environment
ENVIRONMENT=development
DEBUG=true
---

## 📚 API Documentation

Once running, access:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### API Endpoints

#### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login and get JWT token
- `POST /api/v1/auth/api-keys` - Create API key (requires JWT)
- `GET /api/v1/auth/api-keys` - List API keys (requires JWT)
- `DELETE /api/v1/auth/api-keys/{key_id}` - Revoke API key (requires JWT)

#### Agents (requires authentication)
- `POST /api/v1/agents` - Create agent
- `GET /api/v1/agents` - List agents
- `GET /api/v1/agents/{agent_id}` - Get agent details
- `PUT /api/v1/agents/{agent_id}` - Update agent
- `DELETE /api/v1/agents/{agent_id}` - Delete agent
- `POST /api/v1/agents/{agent_id}/chat` - Chat with agent

#### Tasks (requires authentication)
- `POST /api/v1/tasks` - Create task
- `GET /api/v1/tasks` - List tasks
- `GET /api/v1/tasks/{task_id}` - Get task details
- `PUT /api/v1/tasks/{task_id}` - Update task
- `DELETE /api/v1/tasks/{task_id}` - Delete task
- `POST /api/v1/tasks/{task_id}/execute` - Execute task workflow

#### Health
- `GET /api/v1/health` - Health check
- `GET /api/v1/health/db` - Database health
- `GET /api/v1/health/redis` - Redis health

---

## 🔐 Authentication System

### Dual Authentication
The service supports **both** JWT tokens and API keys:

**JWT Tokens** (for users):
- Short-lived access tokens
- OAuth2 password flow
- Suitable for web/mobile apps

**API Keys** (for services):
- Long-lived credentials
- Service-to-service authentication
- Revocable and auditable

**Priority Order**:
1. Try JWT from `Authorization: Bearer <token>`
2. Try API key from `X-API-Key: <key>`
3. Return 401 if neither valid

All protected endpoints accept both methods.

---

## 📊 Monitoring & Observability

### Available Services
- **Prometheus**: http://localhost:9090 - Metrics collection
- **Grafana**: http://localhost:3000 - Dashboards (admin/admin)
- **cAdvisor**: http://localhost:8080 - Container metrics
- **PgAdmin**: http://localhost:5050 - Database admin

### Metrics Collected
- HTTP request duration, status codes, error rates
- Database query performance, connection pool stats
- Redis cache hit/miss rates
- Business metrics (agents created, tasks executed)
- System metrics (CPU, memory, disk I/O)

### Pre-configured Dashboards
1. **API Metrics** - HTTP performance and errors
2. **Database Performance** - Query times and connections
3. **Cache Performance** - Redis hit rates
4. **Business Metrics** - Domain-specific KPIs

---

## 🏗️ Project Structure

```

apps/ai-agents/
├── src/
│ ├── api/v1/endpoints/ # API route handlers
│ │ ├── agents.py # Agent CRUD + chat
│ │ ├── tasks.py # Task management
│ │ ├── auth.py # Authentication
│ │ └── health.py # Health checks
│ ├── agents/ # LangGraph workflows
│ ├── core/ # Core utilities
│ │ ├── config.py # Settings management
│ │ ├── logging.py # Structured logging
│ │ ├── metrics.py # Prometheus metrics
│ │ └── middleware.py # FastAPI middleware
│ ├── infrastructure/ # External integrations
│ │ ├── database.py # DB connection
│ │ ├── llm_service.py # LLM client
│ │ └── repositories/ # Data access layer
│ ├── models/ # Domain & ORM models
│ │ ├── domain.py # Business entities
│ │ ├── agent_orm.py # Agent persistence
│ │ ├── task_orm.py # Task persistence
│ │ ├── user.py # User model
│ │ └── api_key.py # API key model
│ ├── schemas/ # Pydantic schemas
│ ├── services/ # Business logic
│ ├── utils/ # Helper functions
│ │ ├── auth.py # JWT utilities
│ │ └── dual_auth.py # Dual auth system
│ └── main.py # Application entry
├── tests/ # Test suite
├── migrations/ # Alembic migrations
├── docs/ # Documentation
├── docker-compose.yml # Service orchestration
├── pyproject.toml # Python dependencies
└── README.md # This file

````

---

## 🗄️ Database Migrations

Using **Alembic** for schema version control:

```bash
# Create new migration
uv run alembic revision --autogenerate -m "Add new field"

# Apply migrations
uv run alembic upgrade head

# Rollback migration
uv run alembic downgrade -1

# Check status
uv run alembic current
````

2. **Create migration manually**:

```python
# Example: Add field to model
class User(SQLModel, table=True):
    __tablename__ = "users"
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str = Field(max_length=255)
    # New field
    is_active: bool = Field(default=True)
```

3. **Generate migration**:

```bash
alembic revision --autogenerate -m "Add is_active field to User"
```

---

## 🧪 Testing

```bash
# Run all tests
uv run pytest

# Run with coverage HTML report
uv run pytest --cov=src --cov-report=html --cov-report=term

# Run specific test file
uv run pytest tests/test_health.py -v

# Run only unit tests
uv run pytest tests/ -k "not e2e"

# Run E2E tests
uv run pytest tests/e2e/ -v

# Type checking with mypy
uv run mypy src/

# Linting with ruff
uv run ruff check src/

# Format code
uv run ruff format src/
```

View coverage report: `open htmlcov/index.html`

---

## 🚀 Development Commands

### Using Makefile

```bash
make help          # Show all commands
make dev           # Start dev server
make test          # Run tests
make test-cov      # Run tests with coverage
make lint          # Lint code
make format        # Format code
make migrate       # Run migrations
make docker-up     # Start Docker services
```

### Using UV Scripts (recommended)

```bash
uv run uvicorn src.main:app --reload    # Dev server
uv run pytest --cov=src                 # Tests
uv run ruff check src/ --fix            # Lint
uv run ruff format src/                 # Format
uv run mypy src/                        # Type check
uv run alembic upgrade head             # Migrate
```

---

## � Docker Services

### Start All Services

```bash
docker-compose up -d
```

### Service URLs

- **API**: http://localhost:8000
- **Swagger UI**: http://localhost:8000/docs
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)
- **PgAdmin**: http://localhost:5050
- **cAdvisor**: http://localhost:8080

### View Logs

```bash
docker-compose logs -f api
docker-compose logs -f postgres
docker-compose logs -f redis
```

### Stop Services

```bash
docker-compose down
```

---

## 📖 Documentation

- **[COMPREHENSIVE_GUIDE.md](docs/COMPREHENSIVE_GUIDE.md)** - Complete implementation guide
- **[ARCHITECTURE.md](docs/ARCHITECTURE.md)** - System architecture and design patterns
- **[MONITORING.md](docs/MONITORING.md)** - Monitoring and observability setup
- **[MIGRATIONS.md](docs/MIGRATIONS.md)** - Database migration guide
- **[CONTRIBUTING.md](docs/CONTRIBUTING.md)** - Contribution guidelines

---

## 🔧 Troubleshooting

### Database Connection Issues

```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# View PostgreSQL logs
docker-compose logs postgres

# Restart PostgreSQL
docker-compose restart postgres
```

### Redis Connection Issues

```bash
# Check Redis status
docker-compose ps redis

# Test Redis connection
redis-cli -h localhost -p 6379 ping
```

### Migration Issues

```bash
# Check current migration status
uv run alembic current

# View migration history
uv run alembic history

# Rollback last migration
uv run alembic downgrade -1
```

### Authentication Issues

```bash
# Verify JWT token
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/agents

# Verify API key
curl -H "X-API-Key: YOUR_API_KEY" \
  http://localhost:8000/api/v1/agents
```

---

## 📝 License

MIT License - see [LICENSE](LICENSE) file for details.

---

## 🤝 Contributing

See [CONTRIBUTING.md](docs/CONTRIBUTING.md) for contribution guidelines.

---

## � Contact

For issues or questions, please open an issue on GitHub.

# Start all services (PostgreSQL, PGAdmin, Prometheus, Grafana, cAdvisor)

docker-compose up -d

# Start specific services

docker-compose up -d postgres prometheus grafana

# View logs

docker-compose logs -f

# View specific service logs

docker-compose logs -f prometheus

# Stop services

docker-compose down

# Stop and remove volumes

docker-compose down -v

# Rebuild and start

docker-compose up -d --build

````

### Available Services

Once Docker Compose is running, access:

- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)
- **PGAdmin**: http://localhost:5050 (admin@admin.com/password)
- **cAdvisor**: http://localhost:8080

### Manual Docker Build

```bash
# Build image
docker build -t ai-agents:latest .

# Run container
docker run -d \
  --name ai-agents \
  -p 8000:8000 \
  --env-file .env \
  ai-agents:latest
````

## 📊 Monitoring & Observability

This project includes a complete monitoring stack with Prometheus and Grafana.

### Prometheus Metrics

**Metrics Endpoint**: http://localhost:8000/metrics

**Available Metrics**:

- `http_requests_total` - Total HTTP requests by method, endpoint, and status
- `http_request_duration_seconds` - Request duration histogram
- `http_request_duration_seconds_bucket` - Request duration buckets for percentile calculations
- `http_requests_in_progress` - Currently active requests
- `db_connections` - Active database connections

**Example Queries**:

```promql
# Request rate by endpoint
rate(http_requests_total[1m])

# 95th percentile response time
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Error rate
sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m])) * 100

# Average response time
rate(http_request_duration_seconds_sum[1m]) / rate(http_request_duration_seconds_count[1m])
```

### Grafana Dashboards

**Access Grafana**: http://localhost:3000

- **Username**: admin
- **Password**: admin

**Pre-configured Dashboards**:

1. **AI Agents Service Metrics** (`ai-agents-metrics`)
   - HTTP request rate
   - Request duration (p95, average)
   - Total requests counter
   - Error rate percentage
   - Database connections
   - Requests by endpoint
   - Requests by status code

**Dashboard Features**:

- Real-time metrics (10s refresh)
- Automatic Prometheus data source configuration
- Customizable time ranges
- Filterable by endpoint, method, status
- Color-coded alerts (green/yellow/red for error rates)

### cAdvisor Container Metrics

**Access cAdvisor**: http://localhost:8080

Provides detailed container resource usage:

- CPU usage per container
- Memory usage and limits
- Network I/O
- Filesystem usage
- Container processes

### Adding Custom Metrics

**1. Define metrics in `src/core/metrics.py`**:

```python
from prometheus_client import Counter, Histogram, Gauge

# Custom business metric
user_registrations_total = Counter(
    "user_registrations_total",
    "Total number of user registrations"
)

# LLM inference tracking
llm_inference_duration = Histogram(
    "llm_inference_duration_seconds",
    "LLM inference duration",
    ["model"],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0]
)
```

**2. Record metrics in your code**:

```python
from src.core.metrics import user_registrations_total, llm_inference_duration
import time

# Count events
user_registrations_total.inc()

# Time operations
start = time.time()
result = await llm_call(prompt)
llm_inference_duration.labels(model="gpt-4").observe(time.time() - start)
```

**3. Create Grafana dashboard panels**:

```json
{
  "type": "graph",
  "title": "User Registrations Rate",
  "targets": [
    {
      "expr": "rate(user_registrations_total[5m])",
      "legendFormat": "Registrations/sec"
    }
  ]
}
```

### Logging

Structured JSON logging to stdout:

```json
{
  "timestamp": "2025-11-07T00:00:00.000000Z",
  "level": "info",
  "event": "request_completed",
  "method": "GET",
  "path": "/api/v1/health",
  "status_code": 200,
  "duration": 0.001
}
```

**For detailed monitoring guide, see**: [docs/MONITORING.md](docs/MONITORING.md)

## 🔒 Security

- JWT-based authentication
- Password hashing with bcrypt
- Rate limiting (100 requests/minute by default)
- CORS configuration
- Environment-based secrets
- SQL injection protection via SQLModel/SQLAlchemy

## 🤝 Contributing

1. Create a feature branch
2. Make your changes
3. Write/update tests
4. Update documentation
5. Create migration if needed
6. Submit pull request

## 📝 License

[Your License Here]

## 🔗 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLModel Documentation](https://sqlmodel.tiangolo.com/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)

### Project Documentation

- [Migration Guide](docs/MIGRATIONS.md) - Database migrations with Alembic
- [Monitoring Guide](docs/MONITORING.md) - Prometheus & Grafana setup
- [Architecture Patterns](docs/ABSTRACTIONS.md) - Using abstractions and design patterns
- [Architecture Patterns](docs/ABSTRACTIONS.md)
