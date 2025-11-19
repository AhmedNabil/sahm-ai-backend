"""Agent repository implementation using abstractions."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from src.core.abstractions import AgentRepository
from src.core.logging import logger
from src.enums.domain import AgentStatus
from src.models.agent_orm import AgentORM
from src.models.domain import (
    Agent,
    AgentDescription,
    AgentName,
    AgentType,
    Configuration,
)


class AgentRepositoryImpl(AgentRepository):
    """Concrete implementation of AgentRepository using SQLAlchemy.

    This repository handles persistence of Agent domain entities,
    mapping between rich domain models and simple ORM models.
    """

    def __init__(self, session: AsyncSession):
        """Initialize repository with database session.

        Args:
            session: AsyncSession for database operations
        """
        self.session = session

    async def save(self, entity: Agent) -> Agent:
        """Save an agent entity to the database.

        Args:
            entity: Agent domain entity to save

        Returns:
            Saved agent with updated metadata
        """
        # Convert domain entity to ORM model
        orm_model = AgentORM(
            id=entity.id,
            name=(
                entity.name.value if hasattr(entity.name, "value") else str(entity.name)
            ),
            description=(
                entity.description.value
                if hasattr(entity.description, "value")
                else str(entity.description)
            ),
            agent_type=(
                entity.agent_type.value
                if hasattr(entity.agent_type, "value")
                else str(entity.agent_type)
            ),
            status=(
                entity.status.value
                if hasattr(entity.status, "value")
                else str(entity.status)
            ),
            configuration=(
                entity.configuration.data
                if hasattr(entity.configuration, "data")
                else {}
            ),
            version=entity.version,
        )

        # Use merge to handle both insert and update
        orm_model = await self.session.merge(orm_model)
        await self.session.flush()
        await self.session.refresh(orm_model)

        logger.info(
            "agent_saved",
            agent_id=str(entity.id),
            name=orm_model.name,
            status=orm_model.status,
        )

        # Convert back to domain entity
        return self._orm_to_domain(orm_model)

    async def find_by_id(self, entity_id: UUID) -> Agent | None:
        """Find an agent by ID.

        Args:
            entity_id: UUID of the agent

        Returns:
            Agent domain entity if found, None otherwise
        """
        orm_model = await self.session.get(AgentORM, entity_id)
        if not orm_model:
            return None

        return self._orm_to_domain(orm_model)

    async def find_all(self, skip: int = 0, limit: int = 100) -> list[Agent]:
        """Find all agents with pagination.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of Agent domain entities
        """
        statement = select(AgentORM).offset(skip).limit(limit)
        result = await self.session.execute(statement)
        orm_models = result.scalars().all()

        return [self._orm_to_domain(orm) for orm in orm_models]

    async def delete(self, entity_id: UUID) -> bool:
        """Delete an agent by ID.

        Args:
            entity_id: UUID of the agent to delete

        Returns:
            True if deleted, False if not found
        """
        orm_model = await self.session.get(AgentORM, entity_id)
        if not orm_model:
            return False

        await self.session.delete(orm_model)
        logger.info("agent_deleted", agent_id=str(entity_id))
        return True

    async def exists(self, entity_id: UUID) -> bool:
        """Check if an agent exists.

        Args:
            entity_id: UUID of the agent

        Returns:
            True if agent exists, False otherwise
        """
        orm_model = await self.session.get(AgentORM, entity_id)
        return orm_model is not None

    async def find_by_name(self, name: str) -> Agent | None:
        """Find an agent by name.

        Args:
            name: Agent name to search for

        Returns:
            Agent domain entity if found, None otherwise
        """
        statement = select(AgentORM).where(AgentORM.name == name)
        result = await self.session.execute(statement)
        orm_model = result.scalar_one_or_none()

        if not orm_model:
            return None

        return self._orm_to_domain(orm_model)

    async def find_by_status(self, status: AgentStatus) -> list[Agent]:
        """Find agents by status.

        Args:
            status: AgentStatus enum value

        Returns:
            List of agents with the specified status
        """
        status_value = status.value if hasattr(status, "value") else str(status)
        statement = select(AgentORM).where(AgentORM.status == status_value)
        result = await self.session.execute(statement)
        orm_models = result.scalars().all()

        return [self._orm_to_domain(orm) for orm in orm_models]

    async def find_active_agents(self) -> list[Agent]:
        """Find all active agents.

        Returns:
            List of active agents
        """
        return await self.find_by_status(AgentStatus.ACTIVE)

    def _orm_to_domain(self, orm: AgentORM) -> Agent:
        """Convert ORM model to domain entity.

        Args:
            orm: AgentORM database model

        Returns:
            Agent domain entity
        """
        # Reconstruct domain entity with value objects
        return Agent(
            id=orm.id,
            name=AgentName(value=orm.name),
            description=AgentDescription(value=orm.description),
            agent_type=AgentType(orm.agent_type),
            status=orm.status,  # Pass string directly, Pydantic will convert to enum
            configuration=(
                Configuration(data=orm.configuration)
                if orm.configuration
                else Configuration()
            ),
            version=orm.version,
            created_at=orm.created_at,
        )
