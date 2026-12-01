"""Low-cardinality API and AI metrics plus optional OTLP tracing."""

from __future__ import annotations

import os

from opentelemetry import trace
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

api_requests_total = Counter(
    "ticket_api_requests_total", "HTTP requests served", ["method", "route", "status"]
)
api_request_errors = Counter(
    "ticket_api_request_errors_total", "HTTP requests returning 4xx/5xx", ["method", "route", "status"]
)
api_request_latency = Histogram(
    "ticket_api_request_duration_seconds", "HTTP request duration", ["method", "route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)
llm_tokens_total = Counter(
    "ticket_ai_tokens_total", "AI tokens reported by providers", ["provider", "model", "direction"]
)
llm_cost_usd_total = Counter(
    "ticket_ai_estimated_cost_usd_total", "Estimated AI spend; rates are explicitly configured", ["provider", "model"]
)
llm_cost_unpriced_total = Counter(
    "ticket_ai_unpriced_calls_total", "Live AI calls with token counts but no configured price", ["provider", "model"]
)


def record_ai_usage(provider: str, model: str | None, input_tokens: int | None, output_tokens: int | None) -> None:
    model_label = (model or "unknown")[:80]
    if input_tokens is not None:
        llm_tokens_total.labels(provider, model_label, "input").inc(max(0, input_tokens))
    if output_tokens is not None:
        llm_tokens_total.labels(provider, model_label, "output").inc(max(0, output_tokens))
    if provider == "mock" or input_tokens is None or output_tokens is None:
        return
    try:
        input_rate = float(os.getenv("AI_COST_INPUT_USD_PER_1M", ""))
        output_rate = float(os.getenv("AI_COST_OUTPUT_USD_PER_1M", ""))
        if input_rate < 0 or output_rate < 0:
            raise ValueError
    except ValueError:
        llm_cost_unpriced_total.labels(provider, model_label).inc()
        return
    llm_cost_usd_total.labels(provider, model_label).inc(
        (input_tokens * input_rate + output_tokens * output_rate) / 1_000_000
    )


def metrics_response() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


def configure_tracing() -> None:
    """Export OTLP traces when configured; otherwise keep SDK default no-op behavior."""
    if not os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        return
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import SERVICE_NAME, Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider(
        resource=Resource.create({SERVICE_NAME: os.getenv("OTEL_SERVICE_NAME", "seanergy-ticket-api")})
    )
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
