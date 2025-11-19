"""Unit tests for agent service.

Tests the LangChain agent service including tool execution,
agent creation, and agent running functionality.
"""

from unittest.mock import Mock, patch

import pytest
from langchain_core.messages import AIMessage

from src.services.agent_service import (
    AgentService,
    calculate,
    get_current_time,
    get_weather,
    search_web,
)


class TestAgentTools:
    """Test agent tools."""

    def test_get_weather(self):
        """Test weather tool."""
        result = get_weather.invoke({"city": "Paris"})

        assert "Paris" in result
        assert "sunny" in result.lower() or "weather" in result.lower()
        assert "72" in result or "22" in result

    def test_calculate(self):
        """Test calculate tool."""
        result = calculate.invoke({"expression": "10 + 5"})

        assert "15" in result
        assert "10 + 5" in result

    def test_calculate_error(self):
        """Test calculate tool with invalid expression."""
        result = calculate.invoke({"expression": "invalid expression"})

        assert "Error" in result

    def test_search_web(self):
        """Test web search tool."""
        result = search_web.invoke({"query": "Python programming"})

        assert "Python programming" in result
        assert "result" in result.lower()

    def test_get_current_time(self):
        """Test current time tool."""
        result = get_current_time.invoke({})

        assert "current time" in result.lower()
        # Check if contains a timestamp format (YYYY-MM-DD HH:MM:SS)
        assert any(char.isdigit() for char in result)


class TestAgentService:
    """Test AgentService class."""

    def test_agent_service_initialization(self):
        """Test agent service initialization."""
        service = AgentService()

        assert service.model == "gpt-4o"  # From settings
        assert service.api_key is not None
        assert len(service.tools) == 4
        assert service.tools[0] == get_weather

    def test_create_agent_executor_default(self):
        """Test creating agent executor with defaults."""
        service = AgentService()

        with patch("src.services.agent_service.create_agent") as mock_create:
            mock_agent = Mock()
            mock_create.return_value = mock_agent

            agent = service.create_agent_executor()

            assert agent == mock_agent
            mock_create.assert_called_once()

            # Check that create_agent was called with correct params
            call_kwargs = mock_create.call_args[1]
            assert "tools" in call_kwargs
            assert len(call_kwargs["tools"]) == 4
            assert "system_prompt" in call_kwargs
            assert "helpful" in call_kwargs["system_prompt"].lower()

    def test_create_agent_executor_custom_prompt(self):
        """Test creating agent executor with custom prompt."""
        service = AgentService()
        custom_prompt = "You are a specialized AI assistant."

        with patch("src.services.agent_service.create_agent") as mock_create:
            mock_agent = Mock()
            mock_create.return_value = mock_agent

            agent = service.create_agent_executor(system_prompt=custom_prompt)

            call_kwargs = mock_create.call_args[1]
            assert call_kwargs["system_prompt"] == custom_prompt

    def test_create_agent_executor_custom_tools(self):
        """Test creating agent executor with custom tools."""
        service = AgentService()
        custom_tools = [get_weather, calculate]

        with patch("src.services.agent_service.create_agent") as mock_create:
            mock_agent = Mock()
            mock_create.return_value = mock_agent

            agent = service.create_agent_executor(tools=custom_tools)

            call_kwargs = mock_create.call_args[1]
            assert call_kwargs["tools"] == custom_tools

    @pytest.mark.asyncio
    async def test_run_agent_success(self):
        """Test running agent successfully."""
        service = AgentService()

        # Mock agent
        mock_agent = Mock()
        mock_response = {
            "messages": [AIMessage(content="The weather in London is sunny!")]
        }
        mock_agent.invoke = Mock(return_value=mock_response)

        # Run agent
        result = await service.run_agent(
            agent=mock_agent,
            user_message="What's the weather in London?",
            agent_id="test-agent-123",
        )

        assert result["success"] is True
        assert "sunny" in result["response"].lower()
        assert "duration" in result
        assert result["duration"] >= 0

        # Verify agent.invoke was called
        mock_agent.invoke.assert_called_once()
        call_args = mock_agent.invoke.call_args[0][0]
        assert call_args["messages"][0]["content"] == "What's the weather in London?"

    @pytest.mark.asyncio
    async def test_run_agent_no_messages(self):
        """Test running agent with empty response."""
        service = AgentService()

        # Mock agent with empty response
        mock_agent = Mock()
        mock_agent.invoke = Mock(return_value={"messages": []})

        result = await service.run_agent(
            agent=mock_agent,
            user_message="Test",
            agent_id="test-agent-123",
        )

        assert result["success"] is True
        assert result["response"] == "No response"

    @pytest.mark.asyncio
    async def test_run_agent_error(self):
        """Test running agent with error."""
        service = AgentService()

        # Mock agent that raises error
        mock_agent = Mock()
        mock_agent.invoke = Mock(side_effect=Exception("API Error"))

        result = await service.run_agent(
            agent=mock_agent,
            user_message="Test",
            agent_id="test-agent-123",
        )

        assert result["success"] is False
        assert "error" in result
        assert "API Error" in result["error"]
        assert "duration" in result

    @pytest.mark.asyncio
    async def test_stream_agent(self):
        """Test streaming agent responses."""
        service = AgentService()

        # Mock agent with async stream
        mock_agent = Mock()

        async def mock_astream(messages):
            yield {"chunk": "Hello"}
            yield {"chunk": " world"}

        mock_agent.astream = mock_astream

        # Collect streamed chunks
        chunks = []
        async for chunk in service.stream_agent(
            agent=mock_agent,
            user_message="Test",
            agent_id="test-agent-123",
        ):
            chunks.append(chunk)

        assert len(chunks) == 2
        assert chunks[0] == {"chunk": "Hello"}
        assert chunks[1] == {"chunk": " world"}

    @pytest.mark.asyncio
    async def test_stream_agent_error(self):
        """Test streaming agent with error."""
        service = AgentService()

        # Mock agent that raises error
        mock_agent = Mock()

        async def mock_astream_error(messages):
            raise Exception("Stream Error")
            yield  # Make it a generator

        mock_agent.astream = mock_astream_error

        # Collect streamed chunks
        chunks = []
        async for chunk in service.stream_agent(
            agent=mock_agent,
            user_message="Test",
            agent_id="test-agent-123",
        ):
            chunks.append(chunk)

        assert len(chunks) == 1
        assert "error" in chunks[0]
        assert "Stream Error" in chunks[0]["error"]


class TestAgentServiceIntegration:
    """Integration tests for agent service."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires OpenAI API key")
    async def test_real_agent_weather_query(self):
        """Test real agent with weather query."""
        service = AgentService()
        agent = service.create_agent_executor()

        result = await service.run_agent(
            agent=agent,
            user_message="What's the weather in Paris?",
            agent_id="integration-test",
        )

        assert result["success"] is True
        assert "paris" in result["response"].lower()
        assert result["duration"] > 0

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires OpenAI API key")
    async def test_real_agent_calculation(self):
        """Test real agent with calculation."""
        service = AgentService()
        agent = service.create_agent_executor()

        result = await service.run_agent(
            agent=agent,
            user_message="Calculate 123 * 456",
            agent_id="integration-test",
        )

        assert result["success"] is True
        assert "56088" in result["response"]
        assert result["duration"] > 0
