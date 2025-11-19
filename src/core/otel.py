"""OpenTelemetry configuration for observability.

This module replaces Prometheus client metrics with OpenTelemetry for unified
observability across traces, metrics, and logs.
"""

from opentelemetry import metrics, trace
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

# Service name and resource attributes
SERVICE_NAME = "ai-agents"
SERVICE_VERSION = "1.0.0"

# Resource attributes for all telemetry
resource = Resource.create(
    {
        "service.name": SERVICE_NAME,
        "service.version": SERVICE_VERSION,
        "deployment.environment": "production",
    }
)

# Tracer provider for distributed tracing
tracer_provider = TracerProvider(resource=resource)
trace.set_tracer_provider(tracer_provider)

# Add console exporter for development (replace with OTLP for production)
console_exporter = ConsoleSpanExporter()
tracer_provider.add_span_processor(BatchSpanProcessor(console_exporter))

# Prometheus metric reader for backward compatibility
prometheus_reader = PrometheusMetricReader()

# Meter provider for metrics
meter_provider = MeterProvider(
    resource=resource,
    metric_readers=[prometheus_reader],
)
metrics.set_meter_provider(meter_provider)

# Get meter for creating instruments
meter = meter_provider.get_meter(SERVICE_NAME)

# HTTP Request Metrics
http_requests_counter = meter.create_counter(
    name="http.server.requests",
    description="Total number of HTTP requests",
    unit="1",
)

http_request_duration = meter.create_histogram(
    name="http.server.duration",
    description="HTTP request duration",
    unit="ms",
)

# Database Metrics
db_connections_gauge = meter.create_up_down_counter(
    name="db.connections.active",
    description="Number of active database connections",
    unit="1",
)

db_query_duration = meter.create_histogram(
    name="db.query.duration",
    description="Database query duration",
    unit="ms",
    # buckets=[10, 50, 100, 500, 1000, 5000]
)

# LLM Metrics
llm_calls_counter = meter.create_counter(
    name="llm.calls.total",
    description="Total number of LLM API calls",
    unit="1",
)

llm_inference_duration = meter.create_histogram(
    name="llm.inference.duration",
    description="Time spent processing LLM inference",
    unit="ms",
    # buckets=[100, 300, 500, 1000, 2000, 5000]
)

llm_stream_duration = meter.create_histogram(
    name="llm.stream.duration",
    description="Time spent processing LLM stream inference",
    unit="ms",
    # buckets=[100, 500, 1000, 2000, 5000, 10000]
)

llm_tokens_counter = meter.create_counter(
    name="llm.tokens.total",
    description="Total number of tokens processed",
    unit="1",
)

# Business Metrics
agents_active_gauge = meter.create_up_down_counter(
    name="agents.active",
    description="Number of active agents",
    unit="1",
)

tasks_processed_counter = meter.create_counter(
    name="tasks.processed.total",
    description="Total number of tasks processed",
    unit="1",
)

# Cache Metrics
cache_hits_counter = meter.create_counter(
    name="cache.hits.total",
    description="Total number of cache hits",
    unit="1",
)

cache_misses_counter = meter.create_counter(
    name="cache.misses.total",
    description="Total number of cache misses",
    unit="1",
)


def setup_otel(app):
    """Setup OpenTelemetry instrumentation for FastAPI application.

    Args:
        app: FastAPI application instance

    Example:
        from fastapi import FastAPI
        from src.core.otel import setup_otel

        app = FastAPI()
        setup_otel(app)
    """
    # Instrument FastAPI automatically
    FastAPIInstrumentor.instrument_app(app)

    return app


def get_tracer(name: str = SERVICE_NAME):
    """Get a tracer for creating spans.

    Args:
        name: Name of the tracer (usually module name)

    Returns:
        Tracer instance

    Example:
        from src.core.otel import get_tracer

        tracer = get_tracer(__name__)

        with tracer.start_as_current_span("my_operation") as span:
            span.set_attribute("user_id", 123)
            # ... do work
    """
    return trace.get_tracer(name)


def record_http_request(
    method: str, endpoint: str, status_code: int, duration_ms: float
):
    """Record an HTTP request metric.

    Args:
        method: HTTP method (GET, POST, etc.)
        endpoint: Request endpoint path
        status_code: HTTP status code
        duration_ms: Request duration in milliseconds
    """
    http_requests_counter.add(
        1,
        {
            "http.method": method,
            "http.route": endpoint,
            "http.status_code": status_code,
        },
    )
    http_request_duration.record(
        duration_ms,
        {
            "http.method": method,
            "http.route": endpoint,
        },
    )


def record_llm_call(model: str, duration_ms: float, tokens: int, stream: bool = False):
    """Record an LLM API call metric.

    Args:
        model: LLM model name
        duration_ms: Inference duration in milliseconds
        tokens: Number of tokens processed
        stream: Whether this was a streaming call
    """
    llm_calls_counter.add(1, {"llm.model": model, "llm.stream": str(stream)})
    llm_tokens_counter.add(tokens, {"llm.model": model})

    if stream:
        llm_stream_duration.record(duration_ms, {"llm.model": model})
    else:
        llm_inference_duration.record(duration_ms, {"llm.model": model})


def record_cache_operation(operation: str, hit: bool):
    """Record a cache operation metric.

    Args:
        operation: Cache operation (get, set, delete)
        hit: Whether the cache operation was a hit (for get operations)
    """
    if hit:
        cache_hits_counter.add(1, {"cache.operation": operation})
    else:
        cache_misses_counter.add(1, {"cache.operation": operation})
