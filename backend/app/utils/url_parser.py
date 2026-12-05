from app.security.pii_masking import URL_PATTERN


def extract_urls(text: str, limit: int = 5) -> list[str]:
    return list(dict.fromkeys(match.group(0).rstrip(".,;!?)") for match in URL_PATTERN.finditer(text)))[
        :limit
    ]
