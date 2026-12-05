"""Fail closed if a preconfigured tracer could export private agent contents."""

import os

from app.agents.scam_agent import AIUnavailable
from app.security.secure_logging import silence_ai_libraries


def configure_private_telemetry():
    # Public OpenTelemetry configuration, not a patch to third-party library code.
    os.environ["OTEL_SDK_DISABLED"] = "true"
    os.environ["OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT"] = "false"
    from opentelemetry import trace

    provider = trace.get_tracer_provider()
    if isinstance(provider, trace.ProxyTracerProvider):
        trace.set_tracer_provider(trace.NoOpTracerProvider())
        provider = trace.get_tracer_provider()
    if not isinstance(provider, trace.NoOpTracerProvider):
        raise AIUnavailable("AI requires disabled content tracing", category="privacy_configuration")
    silence_ai_libraries()
