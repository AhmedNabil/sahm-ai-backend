"""LLM Service implementation using LangChain.

This module implements the LLMService abstraction from core.abstractions
using LangChain's ChatOpenAI for OpenAI models.
"""

import time
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from src.core.abstractions import LLMService
from src.core.config import settings
from src.core.logging import get_logger
from src.core.metrics import llm_inference_duration_seconds

logger = get_logger(__name__)


class OpenAILLMService(LLMService):
    """OpenAI LLM service implementation using LangChain."""

    def __init__(
        self,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ):
        """Initialize OpenAI LLM service.

        Args:
            model: Model name (defaults to settings.openai_model_name)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
        """
        self.model = model or settings.openai_model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.api_key = (
            settings.openai_api_key.get_secret_value()
            if settings.openai_api_key
            else None
        )

        logger.info(
            "llm_service_initialized",
            model=self.model,
            temperature=self.temperature,
        )

    def _get_llm(
        self,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatOpenAI:
        """Get a ChatOpenAI instance with the specified parameters.

        Args:
            model: Model name (overrides default)
            temperature: Sampling temperature (overrides default)
            max_tokens: Maximum tokens (overrides default)

        Returns:
            ChatOpenAI instance
        """
        return ChatOpenAI(
            model=model or self.model,
            temperature=temperature if temperature is not None else self.temperature,
            max_tokens=max_tokens or self.max_tokens,
            api_key=self.api_key,
        )

    async def generate_completion(
        self,
        prompt: str,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> str:
        """Generate a text completion from a prompt.

        Args:
            prompt: Input prompt
            model: Model to use (if different from default)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional model-specific parameters

        Returns:
            Generated text completion
        """
        logger.info(
            "generating_completion",
            model=model or self.model,
            prompt_length=len(prompt),
        )

        start_time = time.time()

        try:
            llm = self._get_llm(model, temperature, max_tokens)

            # Generate completion
            message = HumanMessage(content=prompt)
            response = await llm.ainvoke([message])

            duration = time.time() - start_time

            # Record metrics
            llm_inference_duration_seconds.labels(model=model or self.model).observe(
                duration
            )

            logger.info(
                "completion_generated",
                model=model or self.model,
                duration=duration,
                response_length=len(response.content),
            )

            return response.content

        except Exception as e:
            duration = time.time() - start_time

            logger.error(
                "completion_generation_failed",
                model=model or self.model,
                error=str(e),
                duration=duration,
            )
            raise

    async def generate_chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> str:
        """Generate a chat completion from messages.

        Args:
            messages: List of chat messages with 'role' and 'content'
            model: Model to use (if different from default)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional model-specific parameters

        Returns:
            Generated chat response
        """
        logger.info(
            "generating_chat_completion",
            model=model or self.model,
            messages_count=len(messages),
        )

        start_time = time.time()

        try:
            llm = self._get_llm(model, temperature, max_tokens)

            # Convert messages to LangChain format
            langchain_messages = []
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")

                if role == "system":
                    langchain_messages.append(SystemMessage(content=content))
                elif role == "assistant":
                    langchain_messages.append(AIMessage(content=content))
                else:  # user or default
                    langchain_messages.append(HumanMessage(content=content))

            # Generate response
            response = await llm.ainvoke(langchain_messages)

            duration = time.time() - start_time

            # Record metrics
            llm_inference_duration_seconds.labels(model=model or self.model).observe(
                duration
            )

            logger.info(
                "chat_completion_generated",
                model=model or self.model,
                duration=duration,
                response_length=len(response.content),
            )

            return response.content

        except Exception as e:
            duration = time.time() - start_time

            logger.error(
                "chat_completion_generation_failed",
                model=model or self.model,
                error=str(e),
                duration=duration,
            )
            raise

    async def generate_streaming_completion(
        self,
        prompt: str,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ):
        """Generate a streaming text completion.

        Args:
            prompt: Input prompt
            model: Model to use (if different from default)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional model-specific parameters

        Yields:
            Response chunks
        """
        logger.info(
            "generating_streaming_completion",
            model=model or self.model,
            prompt_length=len(prompt),
        )

        start_time = time.time()

        try:
            llm = self._get_llm(model, temperature, max_tokens)

            message = HumanMessage(content=prompt)

            async for chunk in llm.astream([message]):
                yield chunk.content

            duration = time.time() - start_time

            logger.info(
                "streaming_completion_generated",
                model=model or self.model,
                duration=duration,
            )

        except Exception as e:
            duration = time.time() - start_time

            logger.error(
                "streaming_completion_failed",
                model=model or self.model,
                error=str(e),
                duration=duration,
            )
            raise


# Global LLM service instance
llm_service = OpenAILLMService()
