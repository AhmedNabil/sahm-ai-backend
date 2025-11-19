"""Circuit breaker wrapper for external services.

Prevents cascade failures by opening circuit after too many failures.
"""

from circuitbreaker import circuit

from src.core.logging import get_logger

logger = get_logger(__name__)


@circuit(failure_threshold=5, recovery_timeout=60, expected_exception=Exception)
async def call_with_circuit_breaker(func, *args, **kwargs):
    """Call function with circuit breaker protection.

    Args:
        func: Async function to call
        *args: Positional arguments
        **kwargs: Keyword arguments

    Returns:
        Function result

    Raises:
        CircuitBreakerError: If circuit is open
        Exception: Original exception if function fails
    """
    try:
        result = await func(*args, **kwargs)
        logger.debug("circuit_breaker_call_success", func=func.__name__)
        return result
    except Exception as e:
        logger.error(
            "circuit_breaker_call_failed",
            func=func.__name__,
            error=str(e),
            exc_info=True,
        )
        raise


# Specific circuit breakers for different services
@circuit(failure_threshold=5, recovery_timeout=60)
async def call_openai_api(client, **kwargs):
    """Call OpenAI API with circuit breaker.

    Args:
        client: OpenAI client
        **kwargs: API call parameters

    Returns:
        API response

    Raises:
        CircuitBreakerError: If too many failures
    """
    try:
        response = await client.chat.completions.create(**kwargs)
        logger.debug("openai_api_call_success")
        return response
    except Exception as e:
        logger.error("openai_api_call_failed", error=str(e))
        raise


@circuit(failure_threshold=3, recovery_timeout=30)
async def call_anthropic_api(client, **kwargs):
    """Call Anthropic API with circuit breaker.

    Args:
        client: Anthropic client
        **kwargs: API call parameters

    Returns:
        API response

    Raises:
        CircuitBreakerError: If too many failures
    """
    try:
        response = await client.messages.create(**kwargs)
        logger.debug("anthropic_api_call_success")
        return response
    except Exception as e:
        logger.error("anthropic_api_call_failed", error=str(e))
        raise


@circuit(failure_threshold=10, recovery_timeout=120)
async def query_external_api(url: str, method: str = "GET", **kwargs):
    """Query external API with circuit breaker.

    Args:
        url: API URL
        method: HTTP method
        **kwargs: Request parameters

    Returns:
        Response data

    Raises:
        CircuitBreakerError: If too many failures
    """
    import httpx

    try:
        async with httpx.AsyncClient() as client:
            if method == "GET":
                response = await client.get(url, **kwargs)
            elif method == "POST":
                response = await client.post(url, **kwargs)
            else:
                response = await client.request(method, url, **kwargs)

            response.raise_for_status()
            logger.debug(
                "external_api_call_success", url=url, status=response.status_code
            )
            return response.json()
    except Exception as e:
        logger.error("external_api_call_failed", url=url, error=str(e))
        raise
