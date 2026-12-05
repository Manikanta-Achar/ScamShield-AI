"""Projection signed by issuance and accepted for consent-based storage."""

CANONICAL_FIELDS = (
    "sanitized_text",
    "risk_level",
    "risk_score",
    "category",
    "summary",
    "warning_signs",
    "url_analysis",
    "recommendations",
    "language",
    "type",
    "created_at",
)


def canonical_report(model) -> dict:
    data = model.model_dump(mode="json")
    result = {key: data[key] for key in CANONICAL_FIELDS}
    result["risk_level"] = result["risk_level"].upper()
    return result
