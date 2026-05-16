"""OpenTelemetry setup helpers."""

from __future__ import annotations

import os
from typing import Any


def configure_opentelemetry(
    service_name: str = "codextrace",
    *,
    otlp_endpoint: str | None = None,
    console_export: bool | None = None,
) -> Any:
    """Configure a tracer provider if the OpenTelemetry SDK is installed.

    This function enables OTLP or console export for local development and
    production collectors.
    """

    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter, SimpleSpanProcessor
    except Exception:
        return None

    resource = Resource.create({"service.name": service_name})
    provider = TracerProvider(resource=resource)

    endpoint = otlp_endpoint or os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")
    if endpoint:
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))

    if console_export if console_export is not None else os.getenv("CODEXTRACE_CONSOLE_EXPORT") == "1":
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))

    trace.set_tracer_provider(provider)
    return trace.get_tracer("codextrace")


def get_tracer() -> Any:
    try:
        from opentelemetry import trace
    except Exception:
        return None
    return trace.get_tracer("codextrace")
