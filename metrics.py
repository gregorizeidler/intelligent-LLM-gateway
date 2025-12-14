"""Prometheus metrics for observability."""
from prometheus_client import Counter, Histogram, Gauge, generate_latest
from fastapi import Response
import structlog

logger = structlog.get_logger()

# Request metrics
request_count = Counter(
    'llm_gateway_requests_total',
    'Total number of requests',
    ['method', 'endpoint', 'status']
)

request_latency = Histogram(
    'llm_gateway_request_latency_seconds',
    'Request latency in seconds',
    ['endpoint']
)

# LLM provider metrics
llm_requests = Counter(
    'llm_gateway_llm_requests_total',
    'Total LLM requests',
    ['provider', 'model', 'complexity_level', 'status']
)

llm_latency = Histogram(
    'llm_gateway_llm_latency_seconds',
    'LLM response latency in seconds',
    ['provider', 'model']
)

llm_tokens = Counter(
    'llm_gateway_tokens_total',
    'Total tokens processed',
    ['provider', 'model', 'type']  # type: input or output
)

llm_cost = Counter(
    'llm_gateway_cost_total',
    'Total cost in USD',
    ['provider', 'model']
)

# Cache metrics
cache_hits = Counter(
    'llm_gateway_cache_hits_total',
    'Total cache hits',
    ['type']  # type: exact or semantic
)

cache_misses = Counter(
    'llm_gateway_cache_misses_total',
    'Total cache misses'
)

# Circuit breaker metrics
circuit_breaker_state = Gauge(
    'llm_gateway_circuit_breaker_state',
    'Circuit breaker state (0=closed, 1=open)',
    ['provider']
)

circuit_breaker_failures = Counter(
    'llm_gateway_circuit_breaker_failures_total',
    'Total circuit breaker failures',
    ['provider']
)

# Complexity analysis metrics
complexity_score = Histogram(
    'llm_gateway_complexity_score',
    'Complexity analysis score',
    ['level']
)

# Shadow testing metrics
shadow_tests = Counter(
    'llm_gateway_shadow_tests_total',
    'Total shadow tests',
    ['primary_model', 'shadow_model']
)

shadow_similarity = Histogram(
    'llm_gateway_shadow_similarity',
    'Shadow test similarity scores'
)


def record_request(method: str, endpoint: str, status_code: int, latency: float):
    """Record request metrics."""
    request_count.labels(method=method, endpoint=endpoint, status=status_code).inc()
    request_latency.labels(endpoint=endpoint).observe(latency)


def record_llm_request(
    provider: str,
    model: str,
    complexity_level: str,
    success: bool,
    latency: float,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cost: float = 0.0
):
    """Record LLM request metrics."""
    status = "success" if success else "failure"
    llm_requests.labels(
        provider=provider,
        model=model,
        complexity_level=complexity_level,
        status=status
    ).inc()
    
    llm_latency.labels(provider=provider, model=model).observe(latency)
    
    if input_tokens > 0:
        llm_tokens.labels(provider=provider, model=model, type="input").inc(input_tokens)
    
    if output_tokens > 0:
        llm_tokens.labels(provider=provider, model=model, type="output").inc(output_tokens)
    
    if cost > 0:
        llm_cost.labels(provider=provider, model=model).inc(cost)


def record_cache_hit(cache_type: str):
    """Record cache hit."""
    cache_hits.labels(type=cache_type).inc()


def record_cache_miss():
    """Record cache miss."""
    cache_misses.inc()


def record_circuit_breaker_state(provider: str, is_open: bool):
    """Record circuit breaker state."""
    circuit_breaker_state.labels(provider=provider).set(1 if is_open else 0)


def record_circuit_breaker_failure(provider: str):
    """Record circuit breaker failure."""
    circuit_breaker_failures.labels(provider=provider).inc()


def record_complexity_score(level: str, score: float):
    """Record complexity score."""
    complexity_score.labels(level=level).observe(score)


def record_shadow_test(primary_model: str, shadow_model: str, similarity: float):
    """Record shadow test."""
    shadow_tests.labels(primary_model=primary_model, shadow_model=shadow_model).inc()
    shadow_similarity.observe(similarity)


def get_metrics_response() -> Response:
    """Get Prometheus metrics endpoint response."""
    return Response(content=generate_latest(), media_type="text/plain")

