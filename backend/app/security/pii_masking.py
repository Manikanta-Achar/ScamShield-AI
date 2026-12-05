"""Best-effort masking. Unknown secrets in prose or URL paths can still be missed."""

import re
from dataclasses import dataclass
from urllib.parse import urlencode, urlsplit, urlunsplit

URL_PATTERN = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
PLACEHOLDER = re.compile(r"\[(?:[A-Z_]+)\]")


@dataclass(frozen=True)
class MaskResult:
    text: str
    count: int


def mask_url(value: str) -> str:
    try:
        parts = urlsplit(value)
        if not parts.hostname:
            return value
        host = parts.hostname
        if ":" in host:
            host = f"[{host}]"
        if parts.port:
            host += f":{parts.port}"
        query = ""
        if parts.query:
            # Drop keys too: even a parameter name can hold a secret.
            query = urlencode({"redacted": "[MASKED]"})
        fragment = "[MASKED]" if parts.fragment else ""
        return urlunsplit((parts.scheme, host, parts.path, query, fragment))
    except (ValueError, UnicodeError):
        return "[URL_HIDDEN]"


def mask_sensitive(value: str) -> MaskResult:
    count = 0

    def sub(pattern, replacement, text, flags=re.IGNORECASE):
        nonlocal count
        result, matches = re.subn(pattern, replacement, text, flags=flags)
        count += matches
        return result

    def redact_url(match):
        nonlocal count
        before = match.group(0)
        after = mask_url(before)
        count += before != after
        return after

    text = URL_PATTERN.sub(redact_url, value)
    text = sub(r"\bBearer\s+[A-Za-z0-9._~+/-]+=*", "Bearer [TOKEN_HIDDEN]", text)
    text = sub(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", "[TOKEN_HIDDEN]", text)
    text = sub(r"\b(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[A-Za-z0-9_-]{20,}", "[TOKEN_HIDDEN]", text)
    text = sub(
        r"((?:\b(?:password|passwd|pwd|access[_ -]?token|refresh[_ -]?token|api[_ -]?key|secret)\b|ಪಾಸ್‌ವರ್ಡ್|ಗುಪ್ತಪದ)\s*(?:is\s+|[:=\-]\s*))[\"']?(?!\[)[^\s,;\"']+[\"']?",
        r"\1[PASSWORD_HIDDEN]",
        text,
    )
    text = sub(
        r"((?:\b(?:otp|one[ -]?time(?: password| code)?|verification code|security code|pin)\b|ಒಟಿಪಿ|ಓಟಿಪಿ|ಪಿನ್)\s*(?:(?:is|ಅಂದರೆ)\s*|[:=\-]\s*)?)([0-9೦-೯]{4,8})(?![0-9೦-೯])",
        r"\1[OTP_HIDDEN]",
        text,
    )
    text = sub(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", "[EMAIL_HIDDEN]", text)
    text = sub(r"(?<!\w)(?:\+?91[ .-]?)?[6-9]\d{4}[ .-]?\d{5}(?!\w)", "[PHONE_HIDDEN]", text)
    text = sub(r"(?<!\w)\+\d{1,3}(?:[ .()-]*\d){7,14}(?!\w)", "[PHONE_HIDDEN]", text)
    text = sub(r"\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b", "[AADHAAR_HIDDEN]", text)
    text = sub(r"\b(?:\d[ -]?){12,18}\d\b", "[CARD_HIDDEN]", text)
    text = sub(
        r"((?:\b(?:account(?:\s*(?:number|no\.?))?|a/c)\b|ಖಾತೆ ಸಂಖ್ಯೆ)\s*[:=#-]?\s*)\d[\d -]{6,20}\d",
        r"\1[ACCOUNT_HIDDEN]",
        text,
    )
    text = sub(r"(?<!\w)[0-9೦-೯]{4,18}(?!\w)", "[NUMBER_HIDDEN]", text)
    return MaskResult(text=text, count=count)
