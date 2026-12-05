import json

from app.services.phishing_service import RULES_DIR

RECOMMENDATIONS = json.loads((RULES_DIR / "safety_recommendations.json").read_text(encoding="utf-8"))


def recommendations_for(categories: set[str], language: str) -> list[str]:
    specific = [
        item
        for category in sorted(categories)
        if category in RECOMMENDATIONS
        for item in RECOMMENDATIONS[category][language]
    ]
    return list(dict.fromkeys(specific + RECOMMENDATIONS["general"][language]))[:12]
