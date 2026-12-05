import re
import unicodedata


def clean_text(value: str) -> str:
    """Normalize canonical Unicode, preserving Kannada combining marks and actual evidence."""
    text = unicodedata.normalize("NFC", value).replace("\r\n", "\n")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\u202a-\u202e\u2066-\u2069]", "", text)
    return text.strip()
