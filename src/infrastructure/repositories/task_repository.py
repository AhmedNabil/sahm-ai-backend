"""Task repository implementation using abstractions."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from src.core.abstractions import TaskRepository
from src.core.logging import logger
from src.enums.domain import Priority, TaskStatus
from src.models.domain import Task
from src.models.task_orm import TaskORM


class TaskRepositoryImpl(TaskRepository):
    """Concrete implementation of TaskRepository using SQLAlchemy."""

    def __init__(self, session: AsyncSession):
        """Initialize repository with database session.

        Args:
            session: AsyncSession for database operations
        """
        self.session = session

    async def save(self, entity: Task) -> Task:
        """Save a task entity to the database.

        Args:
            entity: Task domain entity to save

        Returns:
            Saved task with updated metadata
        """
        # Convert domain entity to ORM model
        orm_model = TaskORM(
            id=entity.id,
            name=entity.name,
            description=entity.description,
            agent_id=entity.agent_id,
            status=(
                entity.status.value
                if hasattr(entity.status, "value")
                else str(entity.status)
            ),
            priority=(
                entity.priority.value
                if hasattr(entity.priority, "value")
                else str(entity.priority)
            ),
            task_metadata=entity.input_data or {},
            result=entity.output_data,
            version=entity.version,
            started_at=entity.started_at,
            completed_at=entity.completed_at,
        )

        # Use merge to handle both insert and update
        orm_model = await self.session.merge(orm_model)
        await self.session.flush()
        await self.session.refresh(orm_model)

        logger.info(
            "task_saved",
            task_id=str(entity.id),
            name=orm_model.name,
            status=orm_model.status,
            agent_id=str(entity.agent_id),
        )

        return self._orm_to_domain(orm_model)

    async def find_by_id(self, entity_id: UUID) -> Task | None:
        """Find a task by ID.

        Args:
            entity_id: UUID of the task

        Returns:
            Task domain entity if found, None otherwise
        """
        orm_model = await self.session.get(TaskORM, entity_id)
        if not orm_model:
            return None

        return self._orm_to_domain(orm_model)

    async def find_all(self, skip: int = 0, limit: int = 100) -> list[Task]:
        """Find all tasks with pagination.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of Task domain entities
        """
        statement = select(TaskORM).offset(skip).limit(limit)
        result = await self.session.execute(statement)
        orm_models = result.scalars().all()

        return [self._orm_to_domain(orm) for orm in orm_models]

    async def delete(self, entity_id: UUID) -> bool:
        """Delete a task by ID.

        Args:
            entity_id: UUID of the task to delete

        Returns:
            True if deleted, False if not found
        """
        orm_model = await self.session.get(TaskORM, entity_id)
        if not orm_model:
            return False

        await self.session.delete(orm_model)
        logger.info("task_deleted", task_id=str(entity_id))
        return True

    async def exists(self, entity_id: UUID) -> bool:
        """Check if a task exists.

        Args:
            entity_id: UUID of the task

        Returns:
            True if task exists, False otherwise
        """
        orm_model = await self.session.get(TaskORM, entity_id)
        return orm_model is not None

    async def find_by_agent_id(self, agent_id: UUID) -> list[Task]:
        """Find tasks by agent ID.

        Args:
            agent_id: UUID of the agent

        Returns:
            List of tasks for the specified agent
        """
        statement = select(TaskORM).where(TaskORM.agent_id == agent_id)
        result = await self.session.execute(statement)
        orm_models = result.scalars().all()

        return [self._orm_to_domain(orm) for orm in orm_models]

    async def find_by_status(self, status: TaskStatus) -> list[Task]:
        """Find tasks by status.

        Args:
            status: TaskStatus enum value

        Returns:
            List of tasks with the specified status
        """
        status_value = status.value if hasattr(status, "value") else str(status)
        statement = select(TaskORM).where(TaskORM.status == status_value)
        result = await self.session.execute(statement)
        orm_models = result.scalars().all()

        return [self._orm_to_domain(orm) for orm in orm_models]

    async def find_pending_tasks(self) -> list[Task]:
        """Find all pending tasks.

        Returns:
            List of pending tasks
        """
        return await self.find_by_status(TaskStatus.PENDING)

    def _orm_to_domain(self, orm: TaskORM) -> Task:
        """Convert ORM model to domain entity.

        Args:
            orm: TaskORM database model

        Returns:
            Task domain entity
        """
        return Task(
            id=orm.id,
            name=orm.name,
            description=orm.description,
            agent_id=orm.agent_id,
            status=TaskStatus(orm.status),
            priority=Priority(orm.priority),
            input_data=orm.task_metadata or {},
            output_data=orm.result,
            error_message=None,  # Not stored in ORM currently
            started_at=orm.started_at,
            completed_at=orm.completed_at,
            version=orm.version,
            created_at=orm.created_at,
        )
