# AI Agents Service Architecture

## 📁 Project Structure

```
src/
├── api/                 # 🌐 API Layer (FastAPI)
│   ├── routes/         # API endpoints
│   ├── middleware/     # Request/response middleware
│   └── dependencies.py # Dependency injection
│
├── core/               # ⚙️ Core Infrastructure
│   ├── config.py       # Configuration management
│   └── logging.py      # Structured logging
│
├── domain/             # 🎯 Domain Layer
│   ├── entities/       # Business entities
│   ├── events/         # Domain events
│   └── repositories/   # Repository interfaces
│
├── services/           # 🔧 Service Layer
│   ├── agent_service.py    # Agent orchestration
│   ├── task_service.py     # Task management
│   └── auth_service.py     # Authentication
│
├── agents/             # 🤖 LangGraph Agents
│   ├── base.py         # Base agent interface
│   ├── primary/        # Primary agent
│   └── specialists/    # Specialist agents
│
├── models/             # 📊 Data Models
│   ├── schemas.py      # Pydantic schemas
│   └── domain.py       # Domain models
│
├── infrastructure/     # 🏗️ Infrastructure Layer
│   ├── database/       # Database setup
│   ├── external/       # External API clients
│   └── cache/          # Caching layer
│
├── errors/             # ⚠️ Error Handling
│   └── exceptions.py   # Custom exceptions
│
└── main.py            # 🚀 Application entry point
```

## 🏛️ Architecture Layers

### 1. API Layer (`api/`)

**Responsibility**: Handle HTTP requests and responses

```python
# Example: src/api/routes/agents.py
from fastapi import APIRouter, Depends

router = APIRouter()

@router.post("/agents/chat")
async def chat(
    message: str,
    agent_service: AgentService = Depends()
):
    return await agent_service.process_message(message)
```

### 2. Service Layer (`services/`)

**Responsibility**: Business logic orchestration

```python
# Example: src/services/agent_service.py
class AgentService:
    def __init__(
        self,
        repository: AgentRepository,
        event_bus: EventBus
    ):
        self.repository = repository
        self.event_bus = event_bus

    async def process_message(self, message: str):
        # Orchestrate agents, events, etc.
        pass
```

### 3. Domain Layer (`domain/`)

**Responsibility**: Core business logic and rules

```python
# Example: src/domain/entities/agent.py
from dataclasses import dataclass
from uuid import UUID

@dataclass
class Agent:
    id: UUID
    name: str
    status: AgentStatus

    def can_process_task(self, task: Task) -> bool:
        # Business rule
        return self.status == AgentStatus.ACTIVE
```

### 4. Infrastructure Layer (`infrastructure/`)

**Responsibility**: External integrations

```python
# Example: src/infrastructure/database/repositories.py
class SQLAgentRepository(AgentRepository):
    async def get_by_id(self, agent_id: UUID) -> Agent:
        # Database access
        pass
```

## 🔄 Data Flow

```
┌─────────┐       ┌─────────┐       ┌─────────┐       ┌──────────────┐
│ Client  │──────▶│   API   │──────▶│ Service │──────▶│   Domain     │
└─────────┘       └─────────┘       └─────────┘       └──────────────┘
                       │                  │                    │
                       │                  │                    ▼
                       │                  │            ┌──────────────┐
                       │                  └───────────▶│Infrastructure│
                       │                               └──────────────┘
                       ▼
                  Response
```

## 🤖 Agent System

### Agent Types

1. **Primary Agent**: General conversation and routing
2. **Research Agent**: Deep research and analysis
3. **Healthcare Agent**: Medical information specialist
4. **Code Agent**: Code generation and review

### Agent Communication

```python
# src/agents/base.py
from abc import ABC, abstractmethod
from langgraph.graph import StateGraph

class BaseAgent(ABC):
    @abstractmethod
    async def process(self, state: AgentState) -> AgentState:
        pass

    def build_graph(self) -> StateGraph:
        # LangGraph workflow
        pass
```

## 🔐 Security

- **Authentication**: JWT tokens
- **Authorization**: Role-based access control (RBAC)
- **Rate Limiting**: Per-user and per-endpoint
- **Input Validation**: Pydantic schemas

## 📊 Observability

- **Logging**: Structured JSON logs with structlog
- **Tracing**: LangFuse for LLM calls
- **Metrics**: Prometheus-compatible metrics
- **Health Checks**: `/health` endpoint

## 🧪 Testing Strategy

```
tests/
├── unit/           # Unit tests for services, domain
├── integration/    # Integration tests for APIs
├── e2e/           # End-to-end tests
└── fixtures/      # Test data and mocks
```

## 🚀 Getting Started

### 1. Install Dependencies

```bash
cd apps/ai-agents
uv sync
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Run Development Server

```bash
uv run python -m src.main
# or
uvicorn src.main:app --reload
```

### 4. Access API Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 📦 Key Dependencies

- **FastAPI**: Modern web framework
- **LangChain**: LLM framework
- **LangGraph**: Agent workflows
- **SQLModel**: Database ORM
- **Structlog**: Structured logging
- **Pydantic**: Data validation
- **UV**: Package management

## 🎯 Best Practices Implemented

✅ **Clean Architecture** - Clear separation of concerns  
✅ **Domain-Driven Design** - Rich domain models  
✅ **Dependency Injection** - Testable and flexible  
✅ **Type Safety** - Comprehensive type hints  
✅ **Error Handling** - Structured exception hierarchy  
✅ **Async/Await** - Non-blocking I/O  
✅ **Configuration Management** - Environment-based settings  
✅ **Structured Logging** - JSON logs for production

## 📝 Next Steps

1. [ ] Implement agent workflows with LangGraph
2. [ ] Add database models and migrations
3. [ ] Create API endpoints
4. [ ] Write comprehensive tests
5. [ ] Add observability (Langfuse integration)
6. [ ] Implement authentication & authorization
7. [ ] Add rate limiting
8. [ ] Deploy to production

## 🔗 Related Documentation

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [Clean Architecture Principles](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
