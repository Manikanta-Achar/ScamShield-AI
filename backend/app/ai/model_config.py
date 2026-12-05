"""Per-scan, thread-safe budgets shared by SDK hooks, tools, and AWS transport."""

import threading
import time
from dataclasses import dataclass

from app.agents.scam_agent import AIUnavailable


@dataclass(frozen=True)
class ModelLimits:
    max_tokens: int
    max_steps: int
    max_tool_calls: int
    timeout: float
    retries: int

    @classmethod
    def for_scan(cls, settings, request):
        return cls(
            min(settings.ai_max_tokens, request.max_tokens),
            min(settings.ai_max_steps, request.max_steps),
            min(settings.ai_max_tool_calls, request.max_tool_calls),
            max(0.1, settings.max_processing_seconds - 2),
            settings.external_api_retries,
        )


class ExecutionBudget:
    def __init__(self, limits: ModelLimits):
        self.limits = limits
        self.deadline = time.monotonic() + limits.timeout
        self.cancelled = threading.Event()
        self.lock = threading.RLock()
        self.model_calls = 0
        self.provider_calls = 0
        self.tool_calls = 0
        self.network_attempts = 0
        self.output_tokens = 0
        self.input_tokens = 0
        self.transmitted = False
        self.live_response = False
        self.failure_category = None

    def fail(self, category="limit"):
        self.failure_category = self.failure_category or category
        self.cancelled.set()
        raise AIUnavailable(
            "AI execution could not complete within policy",
            cloud_processing_used=self.transmitted,
            category=self.failure_category,
        )

    def check(self):
        if self.cancelled.is_set() or time.monotonic() >= self.deadline:
            self.fail("timeout")

    @property
    def remaining_tokens(self):
        return max(0, self.limits.max_tokens - self.output_tokens)

    def model_call(self):
        with self.lock:
            self.check()
            if self.model_calls >= self.limits.max_steps or self.remaining_tokens == 0:
                self.fail()
            self.model_calls += 1

    def tool_call(self):
        with self.lock:
            self.check()
            if self.tool_calls >= self.limits.max_tool_calls:
                self.fail()
            self.tool_calls += 1

    def before_parameters(self, params, **kwargs):
        with self.lock:
            self.check()
            if not self.remaining_tokens or self.provider_calls >= self.limits.max_steps:
                self.fail()
            self.provider_calls += 1
            inference = params.setdefault("inferenceConfig", {})
            inference["maxTokens"] = min(
                inference.get("maxTokens", self.remaining_tokens), self.remaining_tokens
            )

    def before_send(self, **kwargs):
        with self.lock:
            self.check()
            if self.network_attempts >= self.limits.max_steps * (self.limits.retries + 1):
                self.fail()
            self.network_attempts += 1
            self.transmitted = True

    def after_call(self, parsed, **kwargs):
        with self.lock:
            usage = parsed.get("usage", {})
            inputs, outputs = usage.get("inputTokens"), usage.get("outputTokens")
            if isinstance(inputs, int) and not isinstance(inputs, bool) and inputs >= 0:
                self.input_tokens += inputs
            if isinstance(outputs, int) and not isinstance(outputs, bool) and outputs >= 0:
                self.output_tokens += outputs
            elif "output" in parsed:
                self.output_tokens = self.limits.max_tokens
            if "output" in parsed and self.transmitted:
                self.live_response = True

    def cancel(self):
        self.cancelled.set()

    def usage(self):
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "model_calls": max(self.model_calls, self.provider_calls),
            "tool_calls": self.tool_calls,
            "request_attempts": self.network_attempts,
        }
