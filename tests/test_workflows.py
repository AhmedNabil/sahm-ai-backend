"""Unit tests for LangGraph workflows.

Tests the StateGraph workflows for agent conversations
and task execution.
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest

from src.agents.workflows import (
    check_completion,
    check_task_completion,
    create_agent_workflow,
    create_task_workflow,
    execute_task_step,
    process_message,
)


class TestProcessMessage:
    """Test process_message function."""

    @pytest.mark.asyncio
    async def test_process_message_success(self):
        """Test processing message successfully."""
        state = {
            "messages": [{"role": "user", "content": "Hello"}],
            "agent_id": "test-123",
            "task_id": None,
            "context": {},
            "next_step": None,
            "error": None,
        }

        # Mock ChatOpenAI
        with patch("src.agents.workflows.ChatOpenAI") as mock_chat:
            mock_llm = Mock()
            mock_response = Mock(content="Hi there!")
            mock_llm.ainvoke = AsyncMock(return_value=mock_response)
            mock_chat.return_value = mock_llm

            result = await process_message(state)

        assert len(result["messages"]) == 2
        assert result["messages"][1].content == "Hi there!"
        assert result["error"] is None

    @pytest.mark.asyncio
    async def test_process_message_error(self):
        """Test processing message with error."""
        state = {
            "messages": [{"role": "user", "content": "Hello"}],
            "agent_id": "test-123",
            "task_id": None,
            "context": {},
            "next_step": None,
            "error": None,
        }

        # Mock ChatOpenAI that raises error
        with patch("src.agents.workflows.ChatOpenAI") as mock_chat:
            mock_llm = Mock()
            mock_llm.ainvoke = AsyncMock(side_effect=Exception("API Error"))
            mock_chat.return_value = mock_llm

            result = await process_message(state)

        assert result["error"] == "API Error"


class TestCheckCompletion:
    """Test check_completion function."""

    @pytest.mark.asyncio
    async def test_check_completion_with_error(self):
        """Test check completion when error exists."""
        state = {
            "messages": [],
            "agent_id": "test",
            "task_id": None,
            "context": {},
            "next_step": None,
            "error": "Some error",
        }

        result = await check_completion(state)
        assert result == "end"

    @pytest.mark.asyncio
    async def test_check_completion_goodbye(self):
        """Test check completion with goodbye message."""
        from langchain_core.messages import AIMessage

        state = {
            "messages": [AIMessage(content="Thanks for your help. Goodbye!")],
            "agent_id": "test",
            "task_id": None,
            "context": {},
            "next_step": None,
            "error": None,
        }

        result = await check_completion(state)
        assert result == "end"

    @pytest.mark.asyncio
    async def test_check_completion_done(self):
        """Test check completion with done message."""
        from langchain_core.messages import AIMessage

        state = {
            "messages": [AIMessage(content="The task is done.")],
            "agent_id": "test",
            "task_id": None,
            "context": {},
            "next_step": None,
            "error": None,
        }

        result = await check_completion(state)
        assert result == "end"

    @pytest.mark.asyncio
    async def test_check_completion_continue(self):
        """Test check completion to continue conversation."""
        state = {
            "messages": [Mock(content="How can I help you?")],
            "agent_id": "test",
            "task_id": None,
            "context": {},
            "next_step": None,
            "error": None,
        }

        result = await check_completion(state)
        assert result == "continue"


class TestExecuteTaskStep:
    """Test execute_task_step function."""

    @pytest.mark.asyncio
    async def test_execute_task_step_success(self):
        """Test executing task step successfully."""
        state = {
            "messages": [],
            "task_id": "task-123",
            "task_type": "research",
            "status": "pending",
            "result": None,
            "error": None,
        }

        # Mock ChatOpenAI
        with patch("src.agents.workflows.ChatOpenAI") as mock_chat:
            mock_llm = Mock()
            mock_response = Mock(content="Task completed successfully")
            mock_llm.ainvoke = AsyncMock(return_value=mock_response)
            mock_chat.return_value = mock_llm

            result = await execute_task_step(state)

        assert result["status"] == "completed"
        assert result["result"]["completed"] is True
        assert result["error"] is None
        assert len(result["messages"]) == 2  # System + AI response

    @pytest.mark.asyncio
    async def test_execute_task_step_error(self):
        """Test executing task step with error."""
        state = {
            "messages": [],
            "task_id": "task-123",
            "task_type": "research",
            "status": "pending",
            "result": None,
            "error": None,
        }

        # Mock ChatOpenAI that raises error
        with patch("src.agents.workflows.ChatOpenAI") as mock_chat:
            mock_llm = Mock()
            mock_llm.ainvoke = AsyncMock(side_effect=Exception("Task Error"))
            mock_chat.return_value = mock_llm

            result = await execute_task_step(state)

        assert result["status"] == "failed"
        assert result["error"] == "Task Error"


class TestCheckTaskCompletion:
    """Test check_task_completion function."""

    @pytest.mark.asyncio
    async def test_check_task_completion_failed(self):
        """Test check task completion when failed."""
        state = {
            "messages": [],
            "task_id": "task-123",
            "task_type": "research",
            "status": "failed",
            "result": None,
            "error": "Some error",
        }

        result = await check_task_completion(state)
        assert result == "failed"

    @pytest.mark.asyncio
    async def test_check_task_completion_completed(self):
        """Test check task completion when completed."""
        state = {
            "messages": [],
            "task_id": "task-123",
            "task_type": "research",
            "status": "completed",
            "result": {"output": "Done"},
            "error": None,
        }

        result = await check_task_completion(state)
        assert result == "complete"

    @pytest.mark.asyncio
    async def test_check_task_completion_continue(self):
        """Test check task completion to continue."""
        state = {
            "messages": [],
            "task_id": "task-123",
            "task_type": "research",
            "status": "running",
            "result": None,
            "error": None,
        }

        result = await check_task_completion(state)
        assert result == "continue"


class TestWorkflowCreation:
    """Test workflow creation functions."""

    def test_create_agent_workflow(self):
        """Test creating agent workflow."""
        workflow = create_agent_workflow()

        assert workflow is not None
        # Check that it's a compiled workflow
        assert hasattr(workflow, "invoke")

    def test_create_task_workflow(self):
        """Test creating task workflow."""
        workflow = create_task_workflow()

        assert workflow is not None
        # Check that it's a compiled workflow
        assert hasattr(workflow, "invoke")


class TestWorkflowIntegration:
    """Integration tests for workflows."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires OpenAI API key")
    async def test_agent_workflow_execution(self):
        """Test full agent workflow execution."""
        from src.agents.workflows import agent_workflow

        initial_state = {
            "messages": [{"role": "user", "content": "Hello!"}],
            "agent_id": "test-agent",
            "task_id": None,
            "context": {},
            "next_step": None,
            "error": None,
        }

        result = await agent_workflow.ainvoke(initial_state)

        assert len(result["messages"]) > 1
        assert result["error"] is None

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires OpenAI API key")
    async def test_task_workflow_execution(self):
        """Test full task workflow execution."""
        from src.agents.workflows import task_workflow

        initial_state = {
            "messages": [],
            "task_id": "test-task",
            "task_type": "research",
            "status": "pending",
            "result": None,
            "error": None,
        }

        result = await task_workflow.ainvoke(initial_state)

        assert result["status"] in ["completed", "failed"]
        assert result["result"] is not None or result["error"] is not None
