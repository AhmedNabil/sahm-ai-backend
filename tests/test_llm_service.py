"""Unit tests for LLM service.

Tests the OpenAI LLM service implementation including
text completion, chat completion, and streaming.
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest
from langchain_core.messages import AIMessage

from src.infrastructure.llm_service import OpenAILLMService


class TestOpenAILLMService:
    """Test OpenAILLMService class."""

    def test_llm_service_initialization_defaults(self):
        """Test LLM service initialization with defaults."""
        service = OpenAILLMService()

        assert service.model == "gpt-4o"  # From settings
        assert service.temperature == 0.7
        assert service.max_tokens is None
        assert service.api_key is not None

    def test_llm_service_initialization_custom(self):
        """Test LLM service initialization with custom params."""
        service = OpenAILLMService(
            model="gpt-3.5-turbo",
            temperature=0.5,
            max_tokens=1000,
        )

        assert service.model == "gpt-3.5-turbo"
        assert service.temperature == 0.5
        assert service.max_tokens == 1000

    def test_get_llm_default(self):
        """Test _get_llm with default parameters."""
        service = OpenAILLMService()

        with patch("src.infrastructure.llm_service.ChatOpenAI") as mock_chat:
            llm = service._get_llm()

            mock_chat.assert_called_once()
            call_kwargs = mock_chat.call_args[1]
            assert call_kwargs["model"] == service.model
            assert call_kwargs["temperature"] == service.temperature

    def test_get_llm_custom_params(self):
        """Test _get_llm with custom parameters."""
        service = OpenAILLMService()

        with patch("src.infrastructure.llm_service.ChatOpenAI") as mock_chat:
            llm = service._get_llm(
                model="gpt-4",
                temperature=0.2,
                max_tokens=500,
            )

            call_kwargs = mock_chat.call_args[1]
            assert call_kwargs["model"] == "gpt-4"
            assert call_kwargs["temperature"] == 0.2
            assert call_kwargs["max_tokens"] == 500

    @pytest.mark.asyncio
    async def test_generate_completion_success(self):
        """Test generating completion successfully."""
        service = OpenAILLMService()

        # Mock ChatOpenAI
        mock_llm = Mock()
        mock_response = AIMessage(content="This is a test response.")
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)

        with patch.object(service, "_get_llm", return_value=mock_llm):
            result = await service.generate_completion(
                prompt="Test prompt",
            )

        assert result == "This is a test response."
        mock_llm.ainvoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_completion_with_params(self):
        """Test generating completion with custom parameters."""
        service = OpenAILLMService()

        mock_llm = Mock()
        mock_response = AIMessage(content="Response")
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)

        with patch.object(service, "_get_llm", return_value=mock_llm) as mock_get_llm:
            result = await service.generate_completion(
                prompt="Test",
                model="gpt-4",
                temperature=0.3,
                max_tokens=100,
            )

        # Verify _get_llm was called with correct params
        mock_get_llm.assert_called_once_with("gpt-4", 0.3, 100)
        assert result == "Response"

    @pytest.mark.asyncio
    async def test_generate_completion_error(self):
        """Test generate completion with error."""
        service = OpenAILLMService()

        mock_llm = Mock()
        mock_llm.ainvoke = AsyncMock(side_effect=Exception("API Error"))

        with patch.object(service, "_get_llm", return_value=mock_llm):
            with pytest.raises(Exception) as exc_info:
                await service.generate_completion(prompt="Test")

        assert "API Error" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_generate_chat_completion_success(self):
        """Test generating chat completion successfully."""
        service = OpenAILLMService()

        mock_llm = Mock()
        mock_response = AIMessage(content="Chat response")
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)

        messages = [
            {"role": "system", "content": "You are helpful"},
            {"role": "user", "content": "Hello"},
        ]

        with patch.object(service, "_get_llm", return_value=mock_llm):
            result = await service.generate_chat_completion(messages=messages)

        assert result == "Chat response"
        mock_llm.ainvoke.assert_called_once()

        # Check messages were converted correctly
        call_args = mock_llm.ainvoke.call_args[0][0]
        assert len(call_args) == 2
        assert call_args[0].content == "You are helpful"
        assert call_args[1].content == "Hello"

    @pytest.mark.asyncio
    async def test_generate_chat_completion_message_types(self):
        """Test chat completion with different message types."""
        service = OpenAILLMService()

        mock_llm = Mock()
        mock_response = AIMessage(content="Response")
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)

        messages = [
            {"role": "system", "content": "System message"},
            {"role": "user", "content": "User message"},
            {"role": "assistant", "content": "Assistant message"},
            {"role": "unknown", "content": "Unknown message"},
        ]

        with patch.object(service, "_get_llm", return_value=mock_llm):
            result = await service.generate_chat_completion(messages=messages)

        # Check all messages were processed
        call_args = mock_llm.ainvoke.call_args[0][0]
        assert len(call_args) == 4

    @pytest.mark.asyncio
    async def test_generate_streaming_completion(self):
        """Test generating streaming completion."""
        service = OpenAILLMService()

        # Mock streaming response
        mock_llm = Mock()

        async def mock_astream(messages):
            chunks = [
                Mock(content="Hello"),
                Mock(content=" world"),
                Mock(content="!"),
            ]
            for chunk in chunks:
                yield chunk

        mock_llm.astream = mock_astream

        with patch.object(service, "_get_llm", return_value=mock_llm):
            chunks = []
            async for chunk in service.generate_streaming_completion(
                prompt="Test prompt"
            ):
                chunks.append(chunk)

        assert chunks == ["Hello", " world", "!"]

    @pytest.mark.asyncio
    async def test_generate_streaming_completion_error(self):
        """Test streaming completion with error."""
        service = OpenAILLMService()

        mock_llm = Mock()

        async def mock_astream_error(messages):
            raise Exception("Stream Error")
            yield  # Make it a generator

        mock_llm.astream = mock_astream_error

        with patch.object(service, "_get_llm", return_value=mock_llm):
            with pytest.raises(Exception) as exc_info:
                async for chunk in service.generate_streaming_completion(prompt="Test"):
                    pass

        assert "Stream Error" in str(exc_info.value)


class TestLLMServiceIntegration:
    """Integration tests for LLM service."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires OpenAI API key")
    async def test_real_completion(self):
        """Test real completion with OpenAI API."""
        service = OpenAILLMService()

        result = await service.generate_completion(
            prompt="Say hello in one word",
            max_tokens=10,
        )

        assert len(result) > 0
        assert isinstance(result, str)

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires OpenAI API key")
    async def test_real_chat_completion(self):
        """Test real chat completion with OpenAI API."""
        service = OpenAILLMService()

        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "What is 2+2?"},
        ]

        result = await service.generate_chat_completion(messages=messages)

        assert len(result) > 0
        assert "4" in result

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires OpenAI API key")
    async def test_real_streaming(self):
        """Test real streaming with OpenAI API."""
        service = OpenAILLMService()

        chunks = []
        async for chunk in service.generate_streaming_completion(
            prompt="Count to 3",
            max_tokens=20,
        ):
            chunks.append(chunk)

        assert len(chunks) > 0
        full_response = "".join(chunks)
        assert len(full_response) > 0
