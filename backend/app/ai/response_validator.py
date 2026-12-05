import re

from pydantic import ValidationError

from app.agents.scam_agent import AgentAnalysis, AIUnavailable, StructuredAnalysis
from app.schemas.report_schema import Evidence
from app.security.pii_masking import mask_sensitive
from app.services.language_service import category_label
from app.services.phishing_service import RULES

UNSUPPORTED = re.compile(
    r"\b\d+(?:\.\d+)?\s*%|\b(?:accuracy|probability)\b|\b(?:call|dial)\b.{0,35}\d|"
    r"https?://|\b(?:virustotal|guaranteed safe|completely safe|100% safe|verified safe|verified domain|official website|call this number)\b|"
    r"\breputation\s+(?:is\s+)?(?:clean|safe|verified|malicious)\b|ಸಂಪೂರ್ಣವಾಗಿ ಸುರಕ್ಷಿತ|ಖಚಿತವಾಗಿ ಸುರಕ್ಷಿತ",
    re.IGNORECASE,
)


def _safe_text(value: str) -> bool:
    return len(value) <= 1200 and mask_sensitive(value).text == value and not UNSUPPORTED.search(value)


def validate_structured_response(value, request) -> AgentAnalysis:
    try:
        structured = StructuredAnalysis.model_validate(value)
        text = request.sanitized_content
        all_text = [
            structured.summary,
            *structured.uncertainty,
            *[item.explanation for item in structured.findings],
        ]
        if any(not _safe_text(item) for item in all_text):
            raise ValueError("Unsupported or private output")
        if request.language == "kn" and any(not re.search(r"[\u0c80-\u0cff]", item) for item in all_text):
            raise ValueError("Requested Kannada output is missing")
        seen, findings, warnings = set(), [], []
        labels = {rule["id"]: rule["label"][request.language] for rule in RULES}
        for item in structured.findings:
            if len(item.phrase.strip()) < 3 or item.phrase not in text:
                raise ValueError("Ungrounded finding")
            key = (item.rule_id, item.phrase)
            if key in seen:
                continue
            seen.add(key)
            findings.append(item)
            warnings.append(
                Evidence(
                    label=labels.get(
                        item.rule_id,
                        "Contextual persuasion" if request.language == "en" else "ಸಂದರ್ಭದ ಆಧಾರದ ಒತ್ತಡ",
                    ),
                    phrase=item.phrase,
                    explanation=item.explanation,
                    source="AI",
                )
            )
        # These are provisional server values; ScamService computes final risk from validated signals.
        return AgentAnalysis(
            risk_level="UNKNOWN",
            risk_score=None,
            classification="Insufficient Evidence",
            summary=structured.summary,
            category=category_label(structured.category, request.language),
            warning_signs=warnings,
            findings=findings,
            category_id=structured.category,
            uncertainty=structured.uncertainty,
        )
    except (ValidationError, ValueError, TypeError):
        raise AIUnavailable("AI output failed report validation", category="invalid_output") from None


def validate_agent_response(value, content: str) -> AgentAnalysis:
    try:
        result = AgentAnalysis.model_validate(value)
        if any(not item.phrase or item.phrase not in content for item in result.warning_signs):
            raise ValueError("Ungrounded evidence")
        if any(item.phrase not in content for item in result.findings):
            raise ValueError("Ungrounded contextual finding")
        if result.risk_level == "UNKNOWN" and result.risk_score is not None:
            raise ValueError("Unknown numeric risk")
        if result.risk_level in {"HIGH", "MEDIUM"} and not result.warning_signs:
            raise ValueError("Elevated risk requires grounded evidence")
        expected = {
            "HIGH": "Potential Scam",
            "MEDIUM": "Suspicious",
            "LOW": "No Strong Indicators",
            "UNKNOWN": "Insufficient Evidence",
        }
        if result.classification != expected[result.risk_level]:
            raise ValueError("Inconsistent classification")
        # Model output is untrusted too. Reject output that reintroduces recognizable secrets.
        texts = [
            result.summary,
            result.category,
            *[item.explanation for item in result.warning_signs],
            *[item.label for item in result.warning_signs],
        ]
        if any(not _safe_text(text) for text in texts):
            raise ValueError("Sensitive model output")
        return result
    except (ValidationError, ValueError, TypeError):
        raise AIUnavailable("AI output failed report validation", cloud_processing_used=True) from None
