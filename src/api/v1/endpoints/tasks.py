"""Task management endpoints.

This module provides CRUD operations for tasks including creation,
retrieval, update, and execution tracking.
"""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, Field

from src.consts.app import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from src.consts.http import HTTPStatus
from src.core.abstractions import TaskRepository
from src.core.dependencies import get_task_repository
from src.core.limiter import limiter
from src.core.logging import get_logger
from src.enums.domain import Priority, TaskStatus
from src.models.api_key import APIKey
from src.models.domain import Task
from src.models.user import User
from src.utils.dual_auth import get_current_user_or_api_key

logger = get_logger(__name__)

router = APIRouter()


# Request/Response Models
class TaskCreate(BaseModel):
    """Schema for creating a new task."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Task title",
        examples=["Analyze customer feedback"],
    )
    description: str | None = Field(
        None,
        max_length=1000,
        description="Task description",
    )
    agent_id: UUID | None = Field(
        None,
        description="Agent ID to execute this task",
    )
    priority: str = Field(
        default="normal",
        description="Task priority",
        examples=["low", "normal", "high", "critical"],
    )
    input_data: dict[str, Any] = Field(
        default_factory=dict,
        description="Task input data",
    )


class TaskUpdate(BaseModel):
    """Schema for updating a task."""

    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=1000)
    status: str | None = Field(
        None,
        description="Task status",
        examples=["pending", "running", "completed", "failed"],
    )
    priority: str | None = Field(None)
    result: dict[str, Any] | None = Field(None, description="Task result")


class TaskResponse(BaseModel):
    """Schema for task response."""

    id: UUID = Field(..., description="Task unique identifier")
    title: str = Field(..., description="Task title")
    description: str | None = Field(None, description="Task description")
    agent_id: UUID | None = Field(None, description="Assigned agent ID")
    status: str = Field(..., description="Task status")
    priority: str = Field(..., description="Task priority")
    input_data: dict[str, Any] = Field(..., description="Task input data")
    result: dict[str, Any] | None = Field(None, description="Task result")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    started_at: datetime | None = Field(None, description="Start timestamp")
    completed_at: datetime | None = Field(None, description="Completion timestamp")


class TaskListResponse(BaseModel):
    """Schema for paginated task list response."""

    items: list[TaskResponse] = Field(..., description="List of tasks")
    total: int = Field(..., description="Total number of tasks")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    has_more: bool = Field(..., description="Whether there are more pages")


class TaskExecuteResponse(BaseModel):
    """Schema for task execution response."""

    task_id: UUID = Field(..., description="Task ID")
    status: str = Field(..., description="Execution status")
    message: str = Field(..., description="Status message")
    started_at: datetime = Field(..., description="Execution start time")


def _domain_to_response(task: Task) -> TaskResponse:
    """Convert domain Task entity to TaskResponse DTO.

    Args:
        task: Domain Task entity

    Returns:
        TaskResponse: Pydantic response model
    """
    # Handle both enum and string values defensively
    status_value = (
        task.status.value if hasattr(task.status, "value") else str(task.status)
    )

    # For priority, get the enum name in lowercase
    if hasattr(task.priority, "name"):
        priority_name = task.priority.name.lower()
    else:
        # If it's already a string or number, try to convert to Priority enum
        try:
            priority_enum = Priority(
                int(task.priority)
                if isinstance(task.priority, (int, str))
                and str(task.priority).isdigit()
                else task.priority
            )
            priority_name = priority_enum.name.lower()
        except (ValueError, KeyError):
            priority_name = str(task.priority).lower()

    return TaskResponse(
        id=task.id,
        title=task.name,
        description=task.description,
        agent_id=task.agent_id,
        status=status_value,
        priority=priority_name,
        input_data=task.input_data,
        result=task.output_data,
        created_at=task.created_at,
        updated_at=task.updated_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
    )


@router.post(
    "",
    response_model=TaskResponse,
    status_code=HTTPStatus.CREATED,
    summary="Create Task",
    description="Create a new task for execution",
)
@limiter.limit("100 per minute")
async def create_task(
    task_data: TaskCreate,
    request: Request,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: TaskRepository = Depends(get_task_repository),
) -> TaskResponse:
    """Create a new task.

    Args:
        task_data: Task creation data
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected TaskRepository dependency

    Returns:
        TaskResponse: Created task information
    """
    logger.info("creating_task", task_title=task_data.title)

    # Create domain entity
    now = datetime.utcnow()

    # Convert priority string to Priority enum
    try:
        priority_enum = Priority[task_data.priority.upper()]
    except (KeyError, AttributeError):
        # Default to NORMAL if invalid
        priority_enum = Priority.NORMAL

    task = Task(
        id=uuid4(),
        name=task_data.title,
        description=task_data.description or "",
        agent_id=task_data.agent_id,
        status=TaskStatus("pending"),
        priority=priority_enum,
        input_data=task_data.input_data,
        output_data=None,
        error_message=None,
        created_at=now,
        updated_at=now,
        started_at=None,
        completed_at=None,
    )

    # Save using repository
    saved_task = await repo.save(task)

    logger.info("task_created", task_id=str(saved_task.id))

    return _domain_to_response(saved_task)


@router.get(
    "",
    response_model=TaskListResponse,
    status_code=HTTPStatus.OK,
    summary="List Tasks",
    description="Get a paginated list of all tasks",
)
@limiter.limit("100 per minute")
async def list_tasks(
    request: Request,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: TaskRepository = Depends(get_task_repository),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(
        DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="Items per page",
    ),
    status: str | None = Query(None, description="Filter by status"),
    priority: str | None = Query(None, description="Filter by priority"),
    agent_id: UUID | None = Query(None, description="Filter by agent ID"),
) -> TaskListResponse:
    """Get paginated list of tasks.

    Args:
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected TaskRepository dependency
        page: Page number (1-indexed)
        page_size: Number of items per page
        status: Optional status filter
        priority: Optional priority filter
        agent_id: Optional agent ID filter

    Returns:
        TaskListResponse: Paginated list of tasks
    """
    logger.debug("listing_tasks", page=page, page_size=page_size)

    # Fetch tasks from repository based on filters
    if status:
        tasks = await repo.find_by_status(TaskStatus(status))
    elif agent_id:
        tasks = await repo.find_by_agent_id(agent_id)
    else:
        tasks = await repo.find_all()

    # Apply priority filter if needed (compare by name, not value)
    if priority:
        tasks = [t for t in tasks if t.priority.name.lower() == priority.lower()]

    # Sort by created_at descending
    tasks.sort(key=lambda x: x.created_at, reverse=True)

    # Pagination
    total = len(tasks)
    start = (page - 1) * page_size
    end = start + page_size
    items = tasks[start:end]

    has_more = end < total

    return TaskListResponse(
        items=[_domain_to_response(task) for task in items],
        total=total,
        page=page,
        page_size=page_size,
        has_more=has_more,
    )


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    status_code=HTTPStatus.OK,
    summary="Get Task",
    description="Get a specific task by ID",
)
@limiter.limit("100 per minute")
async def get_task(
    task_id: UUID = Path(..., description="Task ID"),
    request: Request = None,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: TaskRepository = Depends(get_task_repository),
) -> TaskResponse:
    """Get task by ID.

    Args:
        task_id: Task unique identifier
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected TaskRepository dependency

    Returns:
        TaskResponse: Task information

    Raises:
        HTTPException: If task not found (404)
    """
    logger.debug("getting_task", task_id=str(task_id))

    task = await repo.find_by_id(task_id)

    if not task:
        logger.warning("task_not_found", task_id=str(task_id))
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Task with ID {task_id} not found",
        )

    return _domain_to_response(task)


@router.put(
    "/{task_id}",
    response_model=TaskResponse,
    status_code=HTTPStatus.OK,
    summary="Update Task",
    description="Update an existing task",
)
@limiter.limit("100 per minute")
async def update_task(
    task_id: UUID = Path(..., description="Task ID"),
    task_data: TaskUpdate = ...,
    request: Request = None,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: TaskRepository = Depends(get_task_repository),
) -> TaskResponse:
    """Update task.

    Args:
        task_id: Task unique identifier
        task_data: Task update data
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected TaskRepository dependency

    Returns:
        TaskResponse: Updated task information

    Raises:
        HTTPException: If task not found (404)
    """
    logger.info("updating_task", task_id=str(task_id))

    task = await repo.find_by_id(task_id)

    if not task:
        logger.warning("task_not_found", task_id=str(task_id))
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Task with ID {task_id} not found",
        )

    # Update fields
    update_data = task_data.model_dump(exclude_unset=True)

    if "title" in update_data:
        task.name = update_data["title"]
    if "description" in update_data:
        task.description = update_data["description"]
    if "status" in update_data:
        task.status = TaskStatus(update_data["status"])
    if "priority" in update_data:
        try:
            task.priority = Priority[update_data["priority"].upper()]
        except (KeyError, AttributeError):
            pass  # Keep existing priority if invalid
    if "result" in update_data:
        task.output_data = update_data["result"]

    task.updated_at = datetime.utcnow()

    # Set completed_at if status is completed or failed
    status_value = (
        task.status.value if hasattr(task.status, "value") else str(task.status)
    )
    if status_value in ("completed", "failed") and not task.completed_at:
        task.completed_at = datetime.utcnow()

    # Save updated task
    updated_task = await repo.save(task)

    logger.info("task_updated", task_id=str(task_id))

    return _domain_to_response(updated_task)


@router.post(
    "/{task_id}/start",
    response_model=TaskExecuteResponse,
    status_code=HTTPStatus.ACCEPTED,
    summary="Start Task",
    description="Start task execution",
)
@limiter.limit("100 per minute")
async def start_task_execution(
    task_id: UUID = Path(..., description="Task ID"),
    request: Request = None,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: TaskRepository = Depends(get_task_repository),
) -> TaskExecuteResponse:
    """Start a task execution.

    Args:
        task_id: Task unique identifier
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected TaskRepository dependency

    Returns:
        TaskExecuteResponse: Execution status information

    Raises:
        HTTPException: If task not found (404)
    """
    logger.info("starting_task", task_id=str(task_id))

    task = await repo.find_by_id(task_id)

    if not task:
        logger.warning("task_not_found", task_id=str(task_id))
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Task with ID {task_id} not found",
        )

    # Update task status
    now = datetime.utcnow()
    task.status = TaskStatus("running")
    task.started_at = now
    task.updated_at = now

    # Save updated task
    await repo.save(task)

    # NOTE: Background task execution should be implemented using Celery or similar
    # For now, task is marked as running but actual execution needs worker setup
    # See PROJECT_REVIEW.md for Celery implementation recommendations

    logger.info("task_execution_started", task_id=str(task_id))

    return TaskExecuteResponse(
        task_id=task_id,
        status="running",
        message="Task execution started",
        started_at=now,
    )


@router.delete(
    "/{task_id}",
    status_code=HTTPStatus.NO_CONTENT,
    summary="Delete Task",
    description="Delete a task permanently",
)
@limiter.limit("100 per minute")
async def delete_task(
    task_id: UUID = Path(..., description="Task ID"),
    request: Request = None,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: TaskRepository = Depends(get_task_repository),
) -> None:
    """Delete task.

    Args:
        task_id: Task unique identifier
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected TaskRepository dependency

    Raises:
        HTTPException: If task not found (404)
    """
    logger.info("deleting_task", task_id=str(task_id))

    exists = await repo.exists(task_id)

    if not exists:
        logger.warning("task_not_found", task_id=str(task_id))
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Task with ID {task_id} not found",
        )

    await repo.delete(task_id)

    logger.info("task_deleted", task_id=str(task_id))


# Task execution endpoint
class TaskExecutionRequest(BaseModel):
    """Schema for task execution request."""

    input_message: str = Field(
        ...,
        min_length=1,
        description="Input message for task execution",
        examples=["Execute analysis on customer feedback data"],
    )


class TaskExecutionResponse(BaseModel):
    """Schema for task execution response."""

    task_id: str = Field(..., description="Task ID")
    status: str = Field(..., description="Execution status")
    result: dict[str, Any] | None = Field(None, description="Execution result")
    error: str | None = Field(None, description="Error message if failed")
    duration: float = Field(..., description="Execution duration in seconds")


@router.post(
    "/{task_id}/execute",
    response_model=TaskExecutionResponse,
    status_code=HTTPStatus.OK,
    summary="Execute Task",
    description="Execute a task using LangGraph workflow",
)
@limiter.limit("10 per minute")
async def execute_task_workflow(
    task_id: UUID = Path(..., description="Task ID"),
    execution_request: TaskExecutionRequest = ...,
    request: Request = None,
    auth: User | APIKey = Depends(get_current_user_or_api_key),
    repo: TaskRepository = Depends(get_task_repository),
) -> TaskExecutionResponse:
    """Execute a task using LangGraph workflow.

    Args:
        task_id: Task unique identifier
        execution_request: Task execution request data
        request: FastAPI request object (required for rate limiting)
        auth: Authenticated user or API key
        repo: Injected TaskRepository dependency

    Returns:
        TaskExecutionResponse: Execution result

    Raises:
        HTTPException: If task not found (404)

    Example Request:
        ```json
        {
            "input_message": "Analyze the latest customer feedback and provide insights"
        }
        ```
    """
    import time

    from langchain_core.messages import HumanMessage

    from agents.workflows import task_workflow

    logger.info(
        "executing_task_workflow",
        task_id=str(task_id),
        message_length=len(execution_request.input_message),
    )

    # Check if task exists using repository
    task = await repo.find_by_id(task_id)

    if not task:
        logger.warning("task_not_found", task_id=str(task_id))
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Task with ID {task_id} not found",
        )

    start_time = time.time()

    try:
        # Prepare initial state for the workflow
        initial_state = {
            "messages": [HumanMessage(content=execution_request.input_message)],
            "task_id": str(task_id),
            "task_type": task.priority.value,
            "status": "pending",
            "result": None,
            "error": None,
        }

        # Execute the task workflow
        final_state = await task_workflow.ainvoke(initial_state)

        duration = time.time() - start_time

        # Update task in repository
        task.status = TaskStatus(final_state["status"])
        task.updated_at = datetime.utcnow()
        await repo.save(task)

        logger.info(
            "task_workflow_executed",
            task_id=str(task_id),
            status=final_state["status"],
            duration=duration,
        )

        return TaskExecutionResponse(
            task_id=str(task_id),
            status=final_state["status"],
            result=final_state.get("result"),
            error=final_state.get("error"),
            duration=duration,
        )

    except Exception as e:
        duration = time.time() - start_time

        logger.error(
            "task_workflow_failed",
            task_id=str(task_id),
            error=str(e),
            duration=duration,
        )

        # Update task status
        task.status = TaskStatus("failed")
        task.updated_at = datetime.utcnow()
        await repo.save(task)

        raise HTTPException(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            detail=f"Task execution failed: {str(e)}",
        )
