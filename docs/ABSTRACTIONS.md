# Using Abstractions Guide

The `abstractions.py` file contains **Abstract Base Classes (ABCs)** that define contracts/interfaces for services and repositories in the application.

## Purpose

These abstractions help you achieve:

1. **Dependency Inversion**: Business logic doesn't depend on implementation details
2. **Testability**: Easy to create mock implementations for testing
3. **Flexibility**: Change implementations without changing business logic
4. **Clean Architecture**: Separation of concerns with clear layers

## Available Abstractions

### 1. Repository Pattern

The Repository provides an abstraction layer over data access.

#### Base Repository

```python
from core.abstractions import Repository
from models.domain import MyEntity

class MyEntityRepository(Repository[MyEntity]):
    """Concrete implementation of repository for MyEntity."""

    async def save(self, entity: MyEntity) -> MyEntity:
        # Implementation using SQLModel/SQLAlchemy
        async with get_session() as session:
            session.add(entity)
            await session.commit()
            await session.refresh(entity)
            return entity

    async def find_by_id(self, entity_id: UUID) -> Optional[MyEntity]:
        async with get_session() as session:
            return await session.get(MyEntity, entity_id)

    async def find_all(self, skip: int = 0, limit: int = 100) -> List[MyEntity]:
        async with get_session() as session:
            result = await session.execute(
                select(MyEntity).offset(skip).limit(limit)
            )
            return result.scalars().all()

    async def delete(self, entity_id: UUID) -> bool:
        async with get_session() as session:
            entity = await session.get(MyEntity, entity_id)
            if entity:
                await session.delete(entity)
                await session.commit()
                return True
            return False

    async def exists(self, entity_id: UUID) -> bool:
        async with get_session() as session:
            result = await session.execute(
                select(MyEntity).where(MyEntity.id == entity_id)
            )
            return result.first() is not None
```

#### Specialized Repositories

```python
from core.abstractions import AgentRepository, TaskRepository
from models.domain import Agent, Task
from enums.domain import AgentStatus, TaskStatus

class ConcreteAgentRepository(AgentRepository):
    """Implementation of AgentRepository."""

    async def find_by_name(self, name: str) -> Optional[Agent]:
        async with get_session() as session:
            result = await session.execute(
                select(Agent).where(Agent.name == name)
            )
            return result.scalar_one_or_none()

    async def find_by_status(self, status: AgentStatus) -> List[Agent]:
        async with get_session() as session:
            result = await session.execute(
                select(Agent).where(Agent.status == status)
            )
            return result.scalars().all()

    async def find_active_agents(self) -> List[Agent]:
        return await self.find_by_status(AgentStatus.ACTIVE)

class ConcreteTaskRepository(TaskRepository):
    """Implementation of TaskRepository."""

    async def find_by_agent_id(self, agent_id: UUID) -> List[Task]:
        async with get_session() as session:
            result = await session.execute(
                select(Task).where(Task.agent_id == agent_id)
            )
            return result.scalars().all()

    async def find_by_status(self, status: TaskStatus) -> List[Task]:
        async with get_session() as session:
            result = await session.execute(
                select(Task).where(Task.status == status)
            )
            return result.scalars().all()

    async def find_pending_tasks(self) -> List[Task]:
        return await self.find_by_status(TaskStatus.PENDING)
```

### 2. Unit of Work Pattern

The Unit of Work manages transactions and ensures consistency.

```python
from core.abstractions import UnitOfWork
from infrastructure.database import DatabaseManager

class SQLModelUnitOfWork(UnitOfWork):
    """Unit of Work implementation using SQLModel."""

    def __init__(self):
        self.session = None

    async def __aenter__(self):
        self.session = await DatabaseManager.get_session()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            await self.rollback()
        else:
            await self.commit()
        await self.session.close()

    async def commit(self) -> None:
        await self.session.commit()

    async def rollback(self) -> None:
        await self.session.rollback()

# Usage in service layer
async def create_agent_with_task(agent_data, task_data):
    async with SQLModelUnitOfWork() as uow:
        # Create agent
        agent = Agent(**agent_data)
        uow.session.add(agent)
        await uow.session.flush()  # Get agent.id

        # Create task linked to agent
        task = Task(**task_data, agent_id=agent.id)
        uow.session.add(task)

        # Commit happens automatically in __aexit__
        # If any error occurs, rollback happens automatically
```

### 3. Cache Service

```python
from core.abstractions import CacheService
import redis.asyncio as redis
import json

class RedisCacheService(CacheService):
    """Redis implementation of cache service."""

    def __init__(self, redis_url: str):
        self.redis = redis.from_url(redis_url)

    async def get(self, key: str) -> Optional[Any]:
        value = await self.redis.get(key)
        if value:
            return json.loads(value)
        return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        serialized = json.dumps(value)
        if ttl:
            await self.redis.setex(key, ttl, serialized)
        else:
            await self.redis.set(key, serialized)

    async def delete(self, key: str) -> None:
        await self.redis.delete(key)

    async def exists(self, key: str) -> bool:
        return await self.redis.exists(key) > 0

# In-memory implementation for testing
class InMemoryCacheService(CacheService):
    """In-memory cache for testing/development."""

    def __init__(self):
        self.cache = {}

    async def get(self, key: str) -> Optional[Any]:
        return self.cache.get(key)

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        self.cache[key] = value
        # Note: ttl not implemented in simple version

    async def delete(self, key: str) -> None:
        self.cache.pop(key, None)

    async def exists(self, key: str) -> bool:
        return key in self.cache
```

### 4. LLM Service

```python
from core.abstractions import LLMService
import openai

class OpenAILLMService(LLMService):
    """OpenAI implementation of LLM service."""

    def __init__(self, api_key: str, default_model: str = "gpt-4"):
        self.client = openai.AsyncOpenAI(api_key=api_key)
        self.default_model = default_model

    async def generate_completion(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = 0.7,
        max_tokens: Optional[int] = 1000,
        **kwargs
    ) -> str:
        response = await self.client.completions.create(
            model=model or self.default_model,
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        return response.choices[0].text

    async def generate_chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = 0.7,
        max_tokens: Optional[int] = 1000,
        **kwargs
    ) -> str:
        response = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        return response.choices[0].message.content
```

### 5. Message Broker

```python
from core.abstractions import MessageBroker
import asyncio
from typing import Dict, Any, Callable

class InMemoryMessageBroker(MessageBroker):
    """Simple in-memory message broker for development."""

    def __init__(self):
        self.subscriptions: Dict[str, List[Callable]] = {}

    async def publish(self, topic: str, message: Dict[str, Any]) -> None:
        handlers = self.subscriptions.get(topic, [])
        for handler in handlers:
            asyncio.create_task(handler(message))

    async def subscribe(self, topic: str, handler: Callable) -> None:
        if topic not in self.subscriptions:
            self.subscriptions[topic] = []
        self.subscriptions[topic].append(handler)

# Usage example
broker = InMemoryMessageBroker()

async def handle_task_completed(message: Dict[str, Any]):
    print(f"Task completed: {message}")

await broker.subscribe("task.completed", handle_task_completed)
await broker.publish("task.completed", {"task_id": "123", "status": "done"})
```

## Dependency Injection

Use abstractions in dependency injection:

```python
from fastapi import Depends
from core.abstractions import AgentRepository, CacheService, LLMService

# Create concrete implementations
agent_repo = ConcreteAgentRepository()
cache = RedisCacheService("redis://localhost:6379")
llm = OpenAILLMService(api_key="sk-...")

# Use in endpoints
@app.post("/agents")
async def create_agent(
    agent_data: AgentCreate,
    repo: AgentRepository = Depends(lambda: agent_repo),
    cache: CacheService = Depends(lambda: cache)
):
    # Business logic uses abstractions
    agent = await repo.save(Agent(**agent_data.dict()))
    await cache.set(f"agent:{agent.id}", agent.dict(), ttl=3600)
    return agent
```

## Testing with Mocks

Abstractions make it easy to create mocks for testing:

```python
from core.abstractions import AgentRepository
from models.domain import Agent

class MockAgentRepository(AgentRepository):
    """Mock repository for testing."""

    def __init__(self):
        self.agents = {}

    async def save(self, entity: Agent) -> Agent:
        self.agents[entity.id] = entity
        return entity

    async def find_by_id(self, entity_id: UUID) -> Optional[Agent]:
        return self.agents.get(entity_id)

    # ... implement other methods

# In tests
@pytest.fixture
def mock_repo():
    return MockAgentRepository()

async def test_create_agent(mock_repo):
    agent = Agent(name="Test Agent")
    saved = await mock_repo.save(agent)
    assert saved.id is not None
```

## Best Practices

1. **Always program to interfaces**: Use the abstract types in your business logic
2. **Implement concrete classes**: Create implementations in infrastructure layer
3. **Use dependency injection**: Inject implementations through constructors or FastAPI Depends
4. **Keep abstractions focused**: Each interface should have a single responsibility
5. **Don't leak infrastructure details**: Abstractions should be pure business concepts
6. **Test with mocks**: Use mock implementations for unit tests
7. **Document implementations**: Comment on any non-obvious implementation details

## Architecture Layers

```
┌─────────────────────────────────┐
│   API Layer (FastAPI Routes)    │  ← Uses abstractions via DI
└────────────┬────────────────────┘
             │
┌────────────▼────────────────────┐
│   Service Layer (Business Logic) │  ← Uses abstractions
└────────────┬────────────────────┘
             │
┌────────────▼────────────────────┐
│   Abstractions (Interfaces)     │  ← Defines contracts
└────────────┬────────────────────┘
             │
┌────────────▼────────────────────┐
│   Infrastructure (Implementations)│  ← Implements abstractions
└─────────────────────────────────┘
```

## Current Project Status

Currently in the project:

- ✅ `abstractions.py` with interfaces defined
- ✅ `UserRepository` and `SessionRepository` in `infrastructure/repositories/`
- ❌ Need to refactor repositories to implement abstractions
- ❌ Need to add Unit of Work implementation
- ❌ Need to add service layer using abstractions

## Next Steps

1. **Refactor existing repositories** to implement the abstractions
2. **Add Unit of Work** implementation for transaction management
3. **Create service layer** that uses abstractions
4. **Add dependency injection** in FastAPI endpoints
5. **Write tests** using mock implementations
