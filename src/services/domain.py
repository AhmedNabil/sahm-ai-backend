"""Service layer containing application business logic.

This module implements the service layer that orchestrates domain operations
and coordinates between different bounded contexts.
"""

import logging
from typing import Any
from uuid import UUID

from src.core.abstractions import (
    AgentRepository,
    CacheService,
    LLMService,
    MonitoringService,
    TaskRepository,
    UnitOfWork,
)
from src.enums.domain import AgentType, Priority, TaskStatus
from src.errors.base import (
    AgentNotFoundError,
    DomainError,
    ValidationError,
)
from src.models.domain import Agent, AgentDescription, AgentName, Configuration, Task

logger = logging.getLogger(__name__)


class AgentService:
    """Service for managing AI agents.

    This service encapsulates the business logic for agent lifecycle management,
    configuration, and coordination with other services.
    """

    def __init__(
        self,
        agent_repository: AgentRepository,
        unit_of_work: UnitOfWork,
        monitoring_service: MonitoringService,
        cache_service: CacheService | None = None,
    ):
        self._agent_repository = agent_repository
        self._unit_of_work = unit_of_work
        self._monitoring_service = monitoring_service
        self._cache_service = cache_service

    async def create_agent(
        self,
        name: str,
        description: str,
        agent_type: AgentType,
        configuration: dict[str, Any] | None = None,
    ) -> Agent:
        """Create a new agent.

        Args:
            name: Agent name
            description: Agent description
            agent_type: Type of agent
            configuration: Optional configuration data

        Returns:
            Created agent

        Raises:
            ValidationError: If validation fails
            DomainError: If business rules are violated
        """
        try:
            # Validate inputs
            agent_name = AgentName(value=name)
            agent_desc = AgentDescription(value=description)

            # Check if agent with same name already exists
            existing_agent = await self._agent_repository.find_by_name(name)
            if existing_agent:
                raise ValidationError(
                    f"Agent with name '{name}' already exists", field="name", value=name
                )

            # Create configuration value object
            config = Configuration(data=configuration or {})

            # Create new agent
            agent = Agent(
                name=agent_name,
                description=agent_desc,
                agent_type=agent_type,
                configuration=config,
            )

            # Save using unit of work
            async with self._unit_of_work:
                saved_agent = await self._agent_repository.save(agent)
                await self._unit_of_work.commit()

            # Clear cache if available
            if self._cache_service:
                await self._cache_service.delete(f"agent:{saved_agent.id}")
                await self._cache_service.delete("agents:active")

            # Record metrics
            await self._monitoring_service.record_metric(
                "agent.created", 1, {"agent_type": agent_type.value}
            )

            logger.info(f"Created agent {saved_agent.name} with ID {saved_agent.id}")
            return saved_agent

        except Exception as e:
            logger.error(f"Failed to create agent: {e}")
            raise

    async def get_agent(self, agent_id: UUID) -> Agent:
        """Get an agent by ID.

        Args:
            agent_id: Agent ID

        Returns:
            The agent

        Raises:
            AgentNotFoundError: If agent not found
        """
        # Try cache first
        if self._cache_service:
            cached_agent = await self._cache_service.get(f"agent:{agent_id}")
            if cached_agent:
                return Agent.parse_obj(cached_agent)

        agent = await self._agent_repository.find_by_id(agent_id)
        if not agent:
            raise AgentNotFoundError(str(agent_id))

        # Cache the result
        if self._cache_service:
            await self._cache_service.set(
                f"agent:{agent_id}",
                agent.dict(),
                ttl=300,  # 5 minutes
            )

        return agent

    async def activate_agent(self, agent_id: UUID) -> Agent:
        """Activate an agent.

        Args:
            agent_id: Agent ID

        Returns:
            Updated agent

        Raises:
            AgentNotFoundError: If agent not found
            DomainError: If activation fails
        """
        try:
            async with self._unit_of_work:
                agent = await self._agent_repository.find_by_id(agent_id)
                if not agent:
                    raise AgentNotFoundError(str(agent_id))

                agent.activate()
                updated_agent = await self._agent_repository.save(agent)
                await self._unit_of_work.commit()

            # Clear cache
            if self._cache_service:
                await self._cache_service.delete(f"agent:{agent_id}")
                await self._cache_service.delete("agents:active")

            # Record metrics
            await self._monitoring_service.record_metric(
                "agent.activated", 1, {"agent_type": agent.agent_type.value}
            )

            logger.info(f"Activated agent {agent.name} (ID: {agent_id})")
            return updated_agent

        except Exception as e:
            logger.error(f"Failed to activate agent {agent_id}: {e}")
            raise

    async def deactivate_agent(self, agent_id: UUID) -> Agent:
        """Deactivate an agent.

        Args:
            agent_id: Agent ID

        Returns:
            Updated agent
        """
        try:
            async with self._unit_of_work:
                agent = await self._agent_repository.find_by_id(agent_id)
                if not agent:
                    raise AgentNotFoundError(str(agent_id))

                agent.deactivate()
                updated_agent = await self._agent_repository.save(agent)
                await self._unit_of_work.commit()

            # Clear cache
            if self._cache_service:
                await self._cache_service.delete(f"agent:{agent_id}")
                await self._cache_service.delete("agents:active")

            # Record metrics
            await self._monitoring_service.record_metric(
                "agent.deactivated", 1, {"agent_type": agent.agent_type.value}
            )

            logger.info(f"Deactivated agent {agent.name} (ID: {agent_id})")
            return updated_agent

        except Exception as e:
            logger.error(f"Failed to deactivate agent {agent_id}: {e}")
            raise

    async def get_active_agents(self) -> list[Agent]:
        """Get all active agents.

        Returns:
            List of active agents
        """
        # Try cache first
        if self._cache_service:
            cached_agents = await self._cache_service.get("agents:active")
            if cached_agents:
                return [Agent.parse_obj(agent_data) for agent_data in cached_agents]

        agents = await self._agent_repository.find_active_agents()

        # Cache the result
        if self._cache_service:
            await self._cache_service.set(
                "agents:active",
                [agent.dict() for agent in agents],
                ttl=60,  # 1 minute
            )

        return agents

    async def update_agent_configuration(
        self, agent_id: UUID, configuration: dict[str, Any]
    ) -> Agent:
        """Update agent configuration.

        Args:
            agent_id: Agent ID
            configuration: New configuration data

        Returns:
            Updated agent
        """
        try:
            async with self._unit_of_work:
                agent = await self._agent_repository.find_by_id(agent_id)
                if not agent:
                    raise AgentNotFoundError(str(agent_id))

                config = Configuration(data=configuration)
                agent.update_configuration(config)
                updated_agent = await self._agent_repository.save(agent)
                await self._unit_of_work.commit()

            # Clear cache
            if self._cache_service:
                await self._cache_service.delete(f"agent:{agent_id}")

            logger.info(
                f"Updated configuration for agent {agent.name} (ID: {agent_id})"
            )
            return updated_agent

        except Exception as e:
            logger.error(f"Failed to update agent configuration {agent_id}: {e}")
            raise


class TaskService:
    """Service for managing tasks and task execution.

    This service handles task lifecycle, scheduling, and coordination with agents.
    """

    def __init__(
        self,
        task_repository: TaskRepository,
        agent_repository: AgentRepository,
        unit_of_work: UnitOfWork,
        llm_service: LLMService,
        monitoring_service: MonitoringService,
    ):
        self._task_repository = task_repository
        self._agent_repository = agent_repository
        self._unit_of_work = unit_of_work
        self._llm_service = llm_service
        self._monitoring_service = monitoring_service

    async def create_task(
        self,
        name: str,
        description: str,
        agent_id: UUID,
        input_data: dict[str, Any],
        priority: Priority = Priority.NORMAL,
    ) -> Task:
        """Create a new task.

        Args:
            name: Task name
            description: Task description
            agent_id: ID of the agent to execute the task
            input_data: Task input data
            priority: Task priority

        Returns:
            Created task
        """
        try:
            # Validate agent exists and can execute tasks
            agent = await self._agent_repository.find_by_id(agent_id)
            if not agent:
                raise AgentNotFoundError(str(agent_id))

            if not agent.can_execute_task():
                raise DomainError(
                    f"Agent {agent.name} cannot execute tasks in current state: {agent.status}"
                )

            # Create new task
            task = Task(
                name=name,
                description=description,
                agent_id=agent_id,
                priority=priority,
                input_data=input_data,
            )

            # Save task
            async with self._unit_of_work:
                saved_task = await self._task_repository.save(task)
                await self._unit_of_work.commit()

            # Record metrics
            await self._monitoring_service.record_metric(
                "task.created",
                1,
                {
                    "agent_id": str(agent_id),
                    "priority": priority.name,
                },
            )

            logger.info(f"Created task {saved_task.name} for agent {agent.name}")
            return saved_task

        except Exception as e:
            logger.error(f"Failed to create task: {e}")
            raise

    async def execute_task(self, task_id: UUID) -> Task:
        """Execute a task.

        Args:
            task_id: Task ID

        Returns:
            Completed task
        """
        trace_id = await self._monitoring_service.start_trace("task.execute")

        try:
            # Get task and validate
            task = await self._task_repository.find_by_id(task_id)
            if not task:
                raise ValidationError(f"Task with ID {task_id} not found")

            if task.status != TaskStatus.PENDING:
                raise DomainError(f"Task {task_id} is not in pending state")

            # Get agent
            agent = await self._agent_repository.find_by_id(task.agent_id)
            if not agent or not agent.can_execute_task():
                raise DomainError(f"Agent {task.agent_id} cannot execute tasks")

            # Start task execution
            async with self._unit_of_work:
                task.start()
                await self._task_repository.save(task)
                await self._unit_of_work.commit()

            try:
                # Execute task based on agent type and task data
                output_data = await self._execute_task_logic(task, agent)

                # Complete task
                async with self._unit_of_work:
                    task.complete(output_data)
                    completed_task = await self._task_repository.save(task)
                    await self._unit_of_work.commit()

                # Record success metrics
                duration = task.duration() or 0
                await self._monitoring_service.record_metric(
                    "task.completed",
                    1,
                    {
                        "agent_id": str(task.agent_id),
                        "duration": duration,
                    },
                )

                await self._monitoring_service.end_trace(trace_id, success=True)
                logger.info(f"Completed task {task.name} in {duration:.2f}s")
                return completed_task

            except Exception as exec_error:
                # Mark task as failed
                async with self._unit_of_work:
                    task.fail(str(exec_error))
                    await self._task_repository.save(task)
                    await self._unit_of_work.commit()

                await self._monitoring_service.record_metric(
                    "task.failed", 1, {"agent_id": str(task.agent_id)}
                )

                await self._monitoring_service.end_trace(
                    trace_id, success=False, error=str(exec_error)
                )
                logger.error(f"Task {task.name} failed: {exec_error}")
                raise DomainError(f"Task execution failed: {exec_error}")

        except Exception as e:
            await self._monitoring_service.end_trace(
                trace_id, success=False, error=str(e)
            )
            logger.error(f"Failed to execute task {task_id}: {e}")
            raise

    async def _execute_task_logic(self, task: Task, agent: Agent) -> dict[str, Any]:
        """Execute the actual task logic based on agent type.

        Args:
            task: Task to execute
            agent: Agent executing the task

        Returns:
            Task output data
        """
        if agent.agent_type == AgentType.CHAT:
            return await self._execute_chat_task(task, agent)
        elif agent.agent_type == AgentType.ANALYSIS:
            return await self._execute_analysis_task(task, agent)
        elif agent.agent_type == AgentType.MONGODB:
            return await self._execute_mongodb_task(task, agent)
        else:
            return await self._execute_generic_task(task, agent)

    async def _execute_chat_task(self, task: Task, agent: Agent) -> dict[str, Any]:
        """Execute a chat task using LLM service."""
        prompt = task.input_data.get("prompt", "")
        if not prompt:
            raise ValidationError("Chat task requires 'prompt' in input_data")

        response = await self._llm_service.generate_completion(
            prompt=prompt,
            temperature=agent.configuration.get("temperature", 0.2),
            max_tokens=agent.configuration.get("max_tokens", 1000),
        )

        return {
            "response": response,
            "prompt": prompt,
            "agent_id": str(agent.id),
        }

    async def _execute_analysis_task(self, task: Task, agent: Agent) -> dict[str, Any]:
        """Execute an analysis task."""
        data = task.input_data.get("data", {})
        analysis_type = task.input_data.get("analysis_type", "general")

        # Implement specific analysis logic based on type
        # This is a placeholder - implement actual analysis logic

        return {
            "analysis_result": f"Analysis of type {analysis_type} completed",
            "data_processed": len(str(data)),
            "agent_id": str(agent.id),
        }

    async def _execute_mongodb_task(self, task: Task, agent: Agent) -> dict[str, Any]:
        """Execute a MongoDB-related task."""
        query = task.input_data.get("query", {})
        operation = task.input_data.get("operation", "find")

        # Implement MongoDB operations
        # This is a placeholder - implement actual MongoDB logic

        return {
            "operation": operation,
            "query": query,
            "result": "MongoDB operation completed",
            "agent_id": str(agent.id),
        }

    async def _execute_generic_task(self, task: Task, agent: Agent) -> dict[str, Any]:
        """Execute a generic task."""
        return {
            "status": "completed",
            "input_data": task.input_data,
            "agent_id": str(agent.id),
            "message": "Generic task completed successfully",
        }

    async def get_pending_tasks(self) -> list[Task]:
        """Get all pending tasks.

        Returns:
            List of pending tasks
        """
        return await self._task_repository.find_pending_tasks()

    async def get_tasks_for_agent(self, agent_id: UUID) -> list[Task]:
        """Get all tasks for a specific agent.

        Args:
            agent_id: Agent ID

        Returns:
            List of tasks for the agent
        """
        return await self._task_repository.find_by_agent_id(agent_id)
