import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated, Literal, Protocol

from pydantic import Field

from app.schemas.auth_schema import StrictModel
from app.schemas.report_schema import Evidence, URLAnalysis
from app.schemas.scan_schema import InputType, Language, RiskLevel


class AIUnavailable(RuntimeError):
    def __init__(self, message: str, *, cloud_processing_used: bool = False, category: str = "unavailable"):
        super().__init__(message)
        self.cloud_processing_used = cloud_processing_used
        self.category = category


Indicator = Literal[
    "urgency",
    "suspension",
    "bank_identity",
    "government_identity",
    "job_context",
    "reward",
    "otp_request",
    "password_request",
    "payment_demand",
    "upi_pin",
    "social_engineering",
]
ScamCategory = Literal[
    "general", "banking", "otp", "credential", "upi", "job", "lottery", "payment", "impersonation"
]


class ModelFinding(StrictModel):
    rule_id: Indicator
    phrase: str = Field(min_length=1, max_length=500)
    explanation: str = Field(min_length=1, max_length=600)


class StructuredAnalysis(StrictModel):
    """The model supplies grounded findings, never authoritative scores, reputation, or advice."""

    summary: str = Field(min_length=1, max_length=900)
    category: ScamCategory
    findings: list[ModelFinding] = Field(default_factory=list, max_length=15)
    uncertainty: list[Annotated[str, Field(min_length=1, max_length=150)]] = Field(
        default_factory=list, max_length=3
    )


class AnalysisInput(StrictModel):
    sanitized_content: str = Field(max_length=14000)
    input_type: InputType
    language: Language
    rule_findings: list[Evidence]
    url_reputation: list[URLAnalysis]
    max_tokens: int
    max_steps: int
    max_tool_calls: int
    cloud_consent: bool = False
    ocr_confidence: float | None = Field(None, ge=0, le=100)


class AgentAnalysis(StrictModel):
    risk_level: RiskLevel
    risk_score: int | None = Field(None, ge=0, le=100, strict=True)
    classification: Literal["Potential Scam", "Suspicious", "No Strong Indicators", "Insufficient Evidence"]
    summary: str = Field(min_length=1, max_length=1200)
    category: str = Field(max_length=120)
    warning_signs: list[Evidence] = Field(max_length=30)
    findings: list[ModelFinding] = Field(default_factory=list, max_length=15)
    uncertainty: list[Annotated[str, Field(min_length=1, max_length=150)]] = Field(
        default_factory=list, max_length=3
    )
    category_id: ScamCategory = "general"
    cloud_processing_used: bool = False
    token_usage: dict[str, int] = Field(default_factory=dict)


class ScamAgent(Protocol):
    async def analyse(self, analysis_input: AnalysisInput, *, tool_context=None) -> AgentAnalysis: ...


class ScamDetectionAgent:
    """Stateless controller: one official SDK Agent and execution context per permitted scan."""

    def __init__(self, settings, *, tool_names=None):
        self.settings = settings
        # Trusted evaluation callers may reduce permissions; scan payloads cannot select tools.
        self.tool_names = None if tool_names is None else frozenset(tool_names)
        self._pool = None
        self._lock = threading.Lock()
        self._slots = threading.BoundedSemaphore(settings.max_concurrent_ai)
        self._active = set()
        self._live_verified = threading.Event()

    @property
    def live_access_verified(self):
        return self._live_verified.is_set()

    def _run(self, request, budget, context):
        from app.agents.agent_tools import ApprovedSecurityTools, guard_hooks
        from app.ai.bedrock_client import BedrockClient, aws_failure
        from app.ai.private_telemetry import configure_private_telemetry
        from app.ai.prompt_templates import SYSTEM_INSTRUCTIONS, content_message
        from app.ai.response_validator import validate_structured_response
        from app.security.secure_logging import audit, silence_ai_libraries

        model, agent = None, None
        try:
            budget.check()
            configure_private_telemetry()
            from strands import Agent
            from strands.tools.executors import SequentialToolExecutor

            silence_ai_libraries()
            tools = ApprovedSecurityTools(context, budget, tool_names=self.tool_names)
            model = BedrockClient(self.settings).create_model(budget)
            budget.check()
            agent = Agent(
                name="ScamDetectionAgent",
                model=model,
                aux_model=model,
                messages=[],
                system_prompt=SYSTEM_INSTRUCTIONS,
                structured_output_model=StructuredAnalysis,
                tools=tools.sdk_tools(),
                hooks=[guard_hooks(budget, tools)],
                callback_handler=None,
                session_manager=None,
                memory_manager=None,
                storage=None,
                record_direct_tool_call=False,
                load_tools_from_directory=False,
                checkpointing=False,
                background_tasks=False,
                context_manager=False,
                retry_strategy=None,
                tool_executor=SequentialToolExecutor(),
            )
            result = agent(
                content_message(request),
                cancel_signal=budget.cancelled,
                limits={
                    "turns": budget.limits.max_steps,
                    "output_tokens": budget.limits.max_tokens,
                    "structured_output_attempts": 1,
                },
            )
            budget.check()
            structured = getattr(result, "structured_output", None)
            if structured is None:
                budget.fail("invalid_output")
            validated = validate_structured_response(structured, request)
            validated.cloud_processing_used = budget.transmitted
            validated.token_usage = budget.usage()
            if budget.live_response:
                self._live_verified.set()
            audit("ai_analysis_completed", **budget.usage())
            return validated
        except Exception as error:
            failure = aws_failure(error, cloud_processing_used=budget.transmitted)
            audit("ai_analysis_unavailable", error_type=failure.category, **budget.usage())
            raise failure from None
        finally:
            if agent is not None:
                agent.messages.clear()
            if model is not None:
                model.client.close()

    async def analyse(self, analysis_input: AnalysisInput, *, tool_context=None) -> AgentAnalysis:
        from app.agents.agent_tools import SecurityToolContext
        from app.ai.model_config import ExecutionBudget, ModelLimits
        from app.security.pii_masking import mask_sensitive

        if not self.settings.enable_bedrock:
            raise AIUnavailable("Bedrock is disabled", category="disabled")
        if not analysis_input.cloud_consent:
            raise AIUnavailable("Cloud consent is required", category="consent_denied")
        if mask_sensitive(analysis_input.sanitized_content).text != analysis_input.sanitized_content:
            raise AIUnavailable("Input failed the privacy boundary", category="privacy_validation")
        if not self._slots.acquire(blocking=False):
            raise AIUnavailable("AI capacity is busy", category="capacity")
        budget = ExecutionBudget(ModelLimits.for_scan(self.settings, analysis_input))
        context = tool_context or SecurityToolContext(
            analysis_input.sanitized_content,
            analysis_input.language,
            analysis_input.url_reputation,
            cloud_consent=analysis_input.cloud_consent,
        )
        context.loop = asyncio.get_running_loop()
        # A timed-out sync AWS request cannot be recalled. Keep its worker capacity reserved
        # until its socket timeout finishes; cancellation guards prohibit subsequent calls.
        with self._lock:
            if self._pool is None:
                self._pool = ThreadPoolExecutor(
                    max_workers=self.settings.max_concurrent_ai, thread_name_prefix="scamshield-ai"
                )
            self._active.add(budget)
            future = context.loop.run_in_executor(self._pool, self._run, analysis_input, budget, context)

        def finished(completed):
            with self._lock:
                self._active.discard(budget)
            self._slots.release()
            # Retrieve an abandoned worker failure without emitting its contents.
            if not completed.cancelled():
                completed.exception()

        future.add_done_callback(finished)
        try:
            async with asyncio.timeout(budget.limits.timeout):
                return await asyncio.shield(future)
        except TimeoutError:
            budget.cancel()
            raise AIUnavailable(
                "AI request timed out", category="timeout", cloud_processing_used=budget.transmitted
            ) from None
        except asyncio.CancelledError:
            budget.cancel()
            raise

    def close(self):
        with self._lock:
            for budget in self._active:
                budget.cancel()
            if self._pool is not None:
                self._pool.shutdown(wait=False, cancel_futures=True)
