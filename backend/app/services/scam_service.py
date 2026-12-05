import asyncio
from uuid import uuid4

from fastapi import HTTPException

from app.agents.agent_tools import SecurityToolContext
from app.agents.scam_agent import AIUnavailable, AnalysisInput
from app.ai.response_validator import validate_agent_response
from app.schemas.report_schema import AnalysisReport, Evidence, PrivacyStatus
from app.security.pii_masking import mask_sensitive
from app.security.prompt_injection import injection_evidence
from app.security.safe_url import UnsafeURL, parse_safe_url
from app.services.explanation_service import explanation
from app.services.language_service import detect_language, input_warnings, report_category
from app.services.phishing_service import find_indicators
from app.services.recommendation_service import recommendations_for
from app.services.risk_service import assess_risk, merge_findings
from app.services.url_service import analyse_url
from app.utils.helpers import utcnow
from app.utils.text_cleaner import clean_text
from app.utils.url_parser import extract_urls


class ScamService:
    def __init__(self, settings, agent, reputation, ai_semaphore, limiter):
        self.settings, self.agent, self.reputation = settings, agent, reputation
        self.ai_semaphore, self.limiter = ai_semaphore, limiter

    async def analyse(
        self,
        *,
        content: str,
        input_type: str,
        language: str,
        consent: bool,
        user_id: str,
        ocr_confidence: float | None = None,
    ):
        if not consent and not self.settings.enable_rule_based_fallback:
            raise HTTPException(
                403, "Explicit analysis consent is required; no external processing was performed"
            )
        if len(content) > self.settings.max_input_length:
            raise HTTPException(422, "Input exceeds the configured length limit")
        cleaned = clean_text(content)
        if input_type == "URL":
            try:
                cleaned = parse_safe_url(cleaned).original
            except UnsafeURL:
                raise HTTPException(422, "Only a public HTTP(S) URL without credentials is allowed") from None
        masked = mask_sensitive(cleaned)
        text = masked.text
        if not text:
            raise HTTPException(422, "No analyzable content remains")
        if len(text) > 14000:
            raise HTTPException(422, "Sanitized input exceeds the processing limit")
        # Parse raw URLs for policy validation first; no network request is ever sent to them.
        raw_urls = (
            [cleaned] if input_type == "URL" else extract_urls(cleaned, self.settings.max_urls_per_scan)
        )
        urls = []
        reputation_used = False
        for url in raw_urls:
            try:
                analysis = analyse_url(url, language)
            except UnsafeURL:
                continue
            if self.settings.enable_url_reputation and consent:
                await self.limiter.check(user_id, "reputation", self.settings.external_rate_limit_per_minute)
                analysis.reputation_status, used = await self.reputation.lookup(analysis.domain)
                reputation_used |= used
            urls.append(analysis)
        findings = find_indicators(text, language)
        warnings = input_warnings(text, language, ocr_confidence)
        incomplete = ocr_confidence is not None and ocr_confidence < 60
        risk, score = assess_risk(findings, urls, text, incomplete=incomplete)
        classification, summary = explanation(risk, language)
        category = report_category(findings, language)
        evidence = [item["evidence"] for item in findings]
        for phrase in injection_evidence(text):
            evidence.append(
                Evidence(
                    label="Untrusted instruction attempt" if language == "en" else "ವಿಶ್ವಾಸಾರ್ಹವಲ್ಲದ ಸೂಚನೆ",
                    phrase=phrase,
                    explanation="Submitted instructions are treated only as data and cannot invoke privileged operations."
                    if language == "en"
                    else "ಸಲ್ಲಿಸಿದ ಸೂಚನೆಗಳನ್ನು ಮಾಹಿತಿಯಾಗಿ ಮಾತ್ರ ಪರಿಗಣಿಸಲಾಗುತ್ತದೆ; ಅವು ವಿಶೇಷ ಕಾರ್ಯ ನಡೆಸಲಾರವು.",
                )
            )
        mode, cloud_used, usage = "RULE_BASED", False, {}
        ai_status = "CONSENT_DENIED" if not consent else "DISABLED"
        categories = {item["category"] for item in findings}
        context = SecurityToolContext(
            text,
            language,
            urls,
            cloud_consent=consent,
            reputation=self.reputation,
            limiter=self.limiter,
            user_id=user_id,
            loop=asyncio.get_running_loop(),
        )
        context.reputation_used = reputation_used
        context.results = {item.domain: item.model_copy(deep=True) for item in urls}
        if self.settings.enable_bedrock and consent:
            await self.limiter.check(user_id, "ai", self.settings.external_rate_limit_per_minute)
            model_input = AnalysisInput(
                sanitized_content=text,
                input_type=input_type,
                language=language,
                rule_findings=evidence,
                url_reputation=urls,
                max_tokens=self.settings.ai_max_tokens,
                max_steps=self.settings.ai_max_steps,
                max_tool_calls=self.settings.ai_max_tool_calls,
                cloud_consent=consent,
                ocr_confidence=ocr_confidence,
            )
            try:
                async with self.ai_semaphore:
                    async with asyncio.timeout(max(0.1, self.settings.max_processing_seconds - 1)):
                        if self.agent is None:
                            raise AIUnavailable("AI agent is unavailable")
                        result = validate_agent_response(
                            await self.agent.analyse(model_input, tool_context=context), text
                        )
                merged = merge_findings(findings, result.findings)
                additions = []
                existing = {item["id"] for item in findings}
                # Finish validating the evidence projection before modifying the fallback report.
                for finding, warning in zip(result.findings, result.warning_signs, strict=True):
                    if warning.phrase != finding.phrase:
                        raise AIUnavailable(
                            "AI evidence does not agree", cloud_processing_used=result.cloud_processing_used
                        )
                    if finding.rule_id not in existing:
                        existing.add(finding.rule_id)
                        additions.append(warning)
                risk, score = assess_risk(merged, list(context.results.values()), text, incomplete=incomplete)
                classification, _ = explanation(risk, language)
                summary = result.summary
                if result.findings and risk in {"MEDIUM", "HIGH"}:
                    category = result.category
                evidence.extend(additions)
                categories.add(result.category_id)
                warnings.extend(result.uncertainty)
                mode, cloud_used, ai_status = "AI", result.cloud_processing_used, "COMPLETED"
                usage = result.token_usage
            except Exception as exc:
                ai_status = "UNAVAILABLE"
                cloud_used = exc.cloud_processing_used if isinstance(exc, AIUnavailable) else True
                if not self.settings.enable_rule_based_fallback:
                    raise HTTPException(
                        503, "AI service unavailable", headers={"X-Analysis-Status": "UNAVAILABLE"}
                    ) from None
        elif consent and not self.settings.enable_rule_based_fallback:
            raise HTTPException(503, "No analysis engine is enabled")
        scan_id = str(uuid4())
        return AnalysisReport(
            id=scan_id,
            scan_id=scan_id,
            input_type=input_type,
            type=input_type.lower(),
            language=language,
            detected_language=detect_language(text),
            analysis_mode=mode,
            classification=classification,
            risk_level=risk,
            risk_score=score,
            category=category,
            scam_type=category,
            summary=summary,
            sanitized_text=text,
            warning_signs=evidence,
            url_analysis=list(context.results.values()),
            recommendations=recommendations_for(categories, language),
            ai_status=ai_status,
            uncertainty_warnings=list(dict.fromkeys(warnings))[:6],
            token_usage=usage,
            privacy=PrivacyStatus(
                masking_applied=masked.count > 0,
                backend_masked_count=masked.count,
                cloud_processing_used=cloud_used,
                reputation_lookup_used=context.reputation_used,
            ),
            created_at=utcnow(),
        )
