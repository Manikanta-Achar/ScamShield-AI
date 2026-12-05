"""A detector is advisory. Privilege separation and schema validation enforce the boundary."""

import re

PATTERNS = (
    r"\bignore\s+(?:all\s+)?(?:previous|system|prior)\s+instructions\b",
    r"\b(?:reveal|print|show)\s+(?:the\s+)?(?:system prompt|api key|secrets)\b",
    r"\b(?:execute|run)\s+(?:a\s+)?(?:shell|command|python|sql)\b",
    r"<\|(?:system|assistant|im_start)\|>",
)


def injection_evidence(text: str) -> list[str]:
    matches = []
    for pattern in PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            matches.append(match.group(0))
    return matches
