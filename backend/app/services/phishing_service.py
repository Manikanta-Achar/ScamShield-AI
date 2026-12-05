import json
import re
from pathlib import Path

from app.schemas.report_schema import Evidence

RULES_DIR = Path(__file__).resolve().parents[1] / "rules"
RULES = json.loads((RULES_DIR / "phishing_rules.json").read_text(encoding="utf-8"))
NEGATION = re.compile(r"\b(?:never|do not|don't|not to|will not)\b|ಹಂಚಿಕೊಳ್ಳಬೇಡಿ|ನೀಡಬೇಡಿ", re.IGNORECASE)


def find_indicators(text: str, language: str) -> list[dict]:
    findings = []
    for rule in RULES:
        for pattern in rule["patterns"]:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            match = next(
                (m for m in matches if not NEGATION.search(text[max(0, m.start() - 45) : m.start()])), None
            )
            if match:
                findings.append(
                    {
                        "id": rule["id"],
                        "category": rule["category"],
                        "evidence": Evidence(
                            label=rule["label"][language],
                            phrase=match.group(0),
                            explanation=rule["explanation"][language],
                        ),
                    }
                )
                break
    return findings
