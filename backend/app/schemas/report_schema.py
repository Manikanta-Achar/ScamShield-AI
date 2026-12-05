from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator

from app.schemas.auth_schema import StrictModel
from app.schemas.scan_schema import InputType, Language, RiskLevel


class Evidence(StrictModel):
    label: str = Field(min_length=1, max_length=120)
    phrase: str = Field(max_length=500)
    explanation: str = Field(min_length=1, max_length=600)
    source: Literal["RULE_BASED", "AI"] = "RULE_BASED"


class URLAnalysis(StrictModel):
    domain: str = Field(max_length=253)
    reputation_status: Literal["UNVERIFIED", "FLAGGED", "NO_KNOWN_THREATS"] = "UNVERIFIED"
    indicators: list[str] = Field(default_factory=list, max_length=12)


class PrivacyStatus(StrictModel):
    masking_applied: bool = True
    masking_pass_performed: bool = True
    backend_masked_count: int = Field(0, ge=0)
    raw_data_stored: Literal[False] = False
    cloud_processing_used: bool = False
    reputation_lookup_used: bool = False
    report_saved: bool = False
    content_retained: bool = False
    masking_limitations: str = "Automated masking is best-effort; review content before submission."


class AnalysisReport(StrictModel):
    id: str
    scan_id: str
    input_type: InputType
    type: Literal["text", "url", "screenshot"]
    language: Language
    detected_language: Literal["en", "kn", "mixed", "kn-Latn", "unknown"]
    analysis_mode: Literal["RULE_BASED", "AI"]
    classification: Literal["Potential Scam", "Suspicious", "No Strong Indicators", "Insufficient Evidence"]
    risk_level: RiskLevel
    risk_score: int | None = Field(None, ge=0, le=100, strict=True)
    category: str = Field(max_length=120)
    scam_type: str = Field(max_length=120)
    summary: str = Field(min_length=1, max_length=1200)
    sanitized_text: str = Field(max_length=14000)
    warning_signs: list[Evidence] = Field(default_factory=list, max_length=30)
    url_analysis: list[URLAnalysis] = Field(default_factory=list, max_length=10)
    recommendations: list[str] = Field(min_length=1, max_length=12)
    privacy: PrivacyStatus
    ai_status: Literal["DISABLED", "COMPLETED", "UNAVAILABLE", "CONSENT_DENIED"] = "DISABLED"
    uncertainty_warnings: list[Annotated[str, Field(min_length=1, max_length=250)]] = Field(
        default_factory=list, max_length=6
    )
    token_usage: dict[str, int] = Field(default_factory=dict)
    created_at: datetime
    save_token: str | None = Field(None, max_length=6000)
    expires_at: datetime | None = None

    @model_validator(mode="after")
    def grounded_evidence(self):
        if self.privacy.content_retained or not self.privacy.report_saved:
            if any(not e.phrase or e.phrase not in self.sanitized_text for e in self.warning_signs):
                raise ValueError("Evidence must occur in sanitized content")
        if self.risk_level == "UNKNOWN" and self.risk_score is not None:
            raise ValueError("Unknown risk cannot carry a numeric score")
        classifications = {
            "HIGH": "Potential Scam",
            "MEDIUM": "Suspicious",
            "LOW": "No Strong Indicators",
            "UNKNOWN": "Insufficient Evidence",
        }
        if self.classification != classifications[self.risk_level]:
            raise ValueError("Classification must agree with risk")
        if self.type.upper() != self.input_type:
            raise ValueError("Input types must agree")
        return self


class SaveReportRequest(StrictModel):
    scan_id: str = Field(max_length=36)
    save_token: str = Field(max_length=6000)
    sanitized_text: str = Field(max_length=14000)
    risk_level: str = Field(pattern=r"^(?i:low|medium|high|unknown)$")
    risk_score: int | None = Field(None, ge=0, le=100, strict=True)
    category: str = Field(max_length=120)
    summary: str = Field(max_length=1200)
    warning_signs: list[Evidence] = Field(max_length=30)
    url_analysis: list[URLAnalysis] = Field(max_length=10)
    recommendations: list[str] = Field(min_length=1, max_length=12)
    language: Language
    type: Literal["text", "url", "screenshot"]
    created_at: datetime
    # Legacy frontend privacy metadata is accepted for compatibility but never trusted.
    privacy: dict | None = None
    consent: bool = Field(strict=True)
    retain_content: bool = Field(False, strict=True)

    @field_validator("created_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None:
            raise ValueError("Use an ISO timestamp with timezone")
        return value
