from app.services.language_service import SUMMARIES

CLASSIFICATIONS = {
    "HIGH": "Potential Scam",
    "MEDIUM": "Suspicious",
    "LOW": "No Strong Indicators",
    "UNKNOWN": "Insufficient Evidence",
}


def explanation(risk: str, language: str) -> tuple[str, str]:
    return CLASSIFICATIONS[risk], SUMMARIES[language][risk]
