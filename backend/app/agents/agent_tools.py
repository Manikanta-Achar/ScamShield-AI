"""Five read-only tools bound to one scan. The model cannot choose new content or destinations."""

import asyncio
from dataclasses import dataclass, field

from pydantic import Field, ValidationError

from app.agents.scam_agent import AIUnavailable, ScamCategory, StructuredAnalysis
from app.schemas.auth_schema import StrictModel
from app.schemas.report_schema import URLAnalysis
from app.security.safe_url import UnsafeURL, parse_safe_url
from app.services.phishing_service import find_indicators
from app.services.recommendation_service import recommendations_for
from app.services.url_service import DOMAINS


class NoArguments(StrictModel):
    pass


class DomainArguments(StrictModel):
    domain: str = Field(min_length=3, max_length=253, strict=True)


class RecommendationArguments(StrictModel):
    category: ScamCategory = "general"


@dataclass
class SecurityToolContext:
    sanitized_content: str
    language: str
    urls: list[URLAnalysis]
    cloud_consent: bool
    reputation: object | None = None
    limiter: object | None = None
    user_id: str = ""
    loop: asyncio.AbstractEventLoop | None = None
    reputation_used: bool = False
    results: dict[str, URLAnalysis] = field(default_factory=dict)


class ApprovedSecurityTools:
    SCHEMAS = {
        "phishing_pattern_analysis": NoArguments,
        "safe_url_analysis": DomainArguments,
        "threat_intelligence_lookup": DomainArguments,
        "trusted_organisation_verification": DomainArguments,
        "security_recommendations": RecommendationArguments,
    }

    def __init__(self, context: SecurityToolContext, budget, *, tool_names=None):
        self.context, self.budget = context, budget
        self.allowed_names = frozenset(self.SCHEMAS) if tool_names is None else frozenset(tool_names)
        if not self.allowed_names <= self.SCHEMAS.keys():
            raise AIUnavailable("Unknown trusted tool policy", category="tool_not_allowed")
        self.domains = {item.domain: item.model_copy(deep=True) for item in context.urls}

    def arguments(self, name, arguments):
        self.budget.check()
        if name not in self.allowed_names:
            self.budget.fail("tool_not_allowed")
        try:
            validated = self.SCHEMAS[name].model_validate(arguments)
            if isinstance(validated, DomainArguments):
                parsed = parse_safe_url("https://" + validated.domain)
                if parsed.domain != validated.domain or parsed.domain not in self.domains:
                    raise ValueError("Out-of-scope domain")
            return validated
        except (ValidationError, UnsafeURL, ValueError):
            raise AIUnavailable(
                "Tool arguments are outside scan policy",
                category="tool_not_allowed",
                cloud_processing_used=self.budget.transmitted,
            ) from None

    async def _lookup(self, domain):
        context = self.context
        self.budget.check()
        observation = self.domains[domain].model_copy(deep=True)
        if not context.cloud_consent or context.reputation is None:
            return observation.model_dump()
        settings = context.reputation.settings
        if not settings.enable_url_reputation or domain not in settings.reputation_allowed_domains:
            return observation.model_dump()
        # Reuse already obtained server observations; do not bill an identical lookup twice.
        if domain in context.results:
            return context.results[domain].model_dump()
        if context.limiter is not None:
            await context.limiter.check(
                context.user_id, "reputation", settings.external_rate_limit_per_minute
            )
        self.budget.check()
        observation.reputation_status, used = await context.reputation.lookup(domain)
        context.reputation_used |= used
        context.results[domain] = observation
        return observation.model_dump()

    async def execute(self, name, arguments, *, count=True):
        if count:
            self.budget.tool_call()
        data = self.arguments(name, arguments)
        context = self.context
        if name == "phishing_pattern_analysis":
            return {
                "findings": [
                    {"rule_id": item["id"], **item["evidence"].model_dump()}
                    for item in find_indicators(context.sanitized_content, context.language)
                ]
            }
        if name == "safe_url_analysis":
            return self.domains[data.domain].model_dump()
        if name == "trusted_organisation_verification":
            matches = [
                name
                for name, domains in DOMAINS["organizations"].items()
                if any(data.domain == item or data.domain.endswith("." + item) for item in domains)
            ]
            return {
                "domain": data.domain,
                "configured_organisation_matches": matches,
                "verification": "CONFIGURATION_MATCH" if matches else "UNVERIFIED",
                "limitations": "A configured domain match does not prove that a URL or message is safe.",
            }
        if name == "security_recommendations":
            return {"recommendations": recommendations_for({data.category}, context.language)}
        if context.loop is not None and context.loop is not asyncio.get_running_loop():
            # SDK worker has its own loop. HTTPX/PyMongo stay on the FastAPI request loop.
            pending = asyncio.run_coroutine_threadsafe(self._lookup(data.domain), context.loop)
            try:
                return await asyncio.wrap_future(pending)
            finally:
                if not pending.done():
                    pending.cancel()
        return await self._lookup(data.domain)

    def sdk_tools(self):
        from strands import tool

        @tool
        async def phishing_pattern_analysis() -> dict:
            """Read actual phishing-pattern matches in the current sanitized scan."""
            return await self.execute("phishing_pattern_analysis", {}, count=False)

        @tool
        async def safe_url_analysis(domain: str) -> dict:
            """Read server-validated URL patterns for a domain already present in this scan."""
            return await self.execute("safe_url_analysis", {"domain": domain}, count=False)

        @tool
        async def threat_intelligence_lookup(domain: str) -> dict:
            """Read permitted domain reputation; unapproved or unavailable information stays UNVERIFIED."""
            return await self.execute("threat_intelligence_lookup", {"domain": domain}, count=False)

        @tool
        async def trusted_organisation_verification(domain: str) -> dict:
            """Compare a submitted domain with maintained organisation configuration without guaranteeing safety."""
            return await self.execute("trusted_organisation_verification", {"domain": domain}, count=False)

        @tool
        async def security_recommendations(category: str = "general") -> dict:
            """Read curated guidance for a supported scam category in the requested language."""
            return await self.execute("security_recommendations", {"category": category}, count=False)

        candidates = {
            "phishing_pattern_analysis": phishing_pattern_analysis,
            "safe_url_analysis": safe_url_analysis,
            "threat_intelligence_lookup": threat_intelligence_lookup,
            "trusted_organisation_verification": trusted_organisation_verification,
            "security_recommendations": security_recommendations,
        }
        return [value for name, value in candidates.items() if name in self.allowed_names]


def guard_hooks(budget, tools):
    """Use the installed SDK's official hook events, including its structured-output tool."""
    from strands.hooks import BeforeModelCallEvent, BeforeToolCallEvent, HookProvider

    class BudgetHooks(HookProvider):
        def register_hooks(self, registry, **kwargs):
            registry.add_callback(BeforeModelCallEvent, self.before_model)
            registry.add_callback(BeforeToolCallEvent, self.before_tool)

        def before_model(self, event):
            budget.model_call()

        def before_tool(self, event):
            budget.tool_call()
            name, arguments = event.tool_use.get("name"), event.tool_use.get("input", {})
            if name == StructuredAnalysis.__name__:
                try:
                    StructuredAnalysis.model_validate(arguments)
                except ValidationError:
                    budget.fail("invalid_output")
            else:
                tools.arguments(name, arguments)

    return BudgetHooks()
