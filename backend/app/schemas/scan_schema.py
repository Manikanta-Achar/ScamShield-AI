from typing import Literal

from pydantic import Field, field_validator

from app.schemas.auth_schema import StrictModel

Language = Literal["en", "kn"]
InputType = Literal["TEXT", "URL", "SCREENSHOT"]
RiskLevel = Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"]


class TextScanRequest(StrictModel):
    text: str = Field(min_length=10, max_length=10000, strict=True)
    language: Language = "en"
    consent: bool = Field(strict=True)

    @field_validator("text")
    @classmethod
    def meaningful(cls, value):
        if len(value.strip()) < 10:
            raise ValueError("Provide at least 10 non-padding characters")
        return value


class ScreenshotScanRequest(TextScanRequest):
    ocr_confidence: float | None = Field(None, ge=0, le=100)


class URLScanRequest(StrictModel):
    url: str = Field(min_length=3, max_length=2048, strict=True)
    language: Language = "en"
    consent: bool = Field(strict=True)
