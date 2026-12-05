import json
from difflib import SequenceMatcher

from app.schemas.report_schema import URLAnalysis
from app.security.safe_url import parse_safe_url
from app.services.phishing_service import RULES_DIR

DOMAINS = json.loads((RULES_DIR / "trusted_domains.json").read_text(encoding="utf-8"))


def analyse_url(value: str, language: str = "en") -> URLAnalysis:
    parsed = parse_safe_url(value)
    domain = parsed.domain
    indicators = []
    messages = {
        "ip": (
            "IP-address URL; the address alone cannot establish an organization's identity.",
            "ಐಪಿ ವಿಳಾಸದ ಕೊಂಡಿ; ಇದು ಸಂಸ್ಥೆಯ ಗುರುತನ್ನು ದೃಢಪಡಿಸುವುದಿಲ್ಲ.",
        ),
        "short": ("Shortened link hides its final destination.", "ಕಿರು ಕೊಂಡಿ ಅಂತಿಮ ತಾಣವನ್ನು ಮರೆಮಾಡುತ್ತದೆ."),
        "unicode": (
            "Internationalized domain; review for possible visual impersonation.",
            "ಅಂತರರಾಷ್ಟ್ರೀಯ ಅಕ್ಷರಗಳ ಡೊಮೇನ್; ದೃಶ್ಯ ಸೋಗನ್ನು ಪರಿಶೀಲಿಸಿ.",
        ),
        "subdomain": (
            "Many subdomains can obscure the controlling domain.",
            "ಹಲವು ಉಪಡೊಮೇನ್‌ಗಳು ನಿಜವಾದ ಡೊಮೇನ್ ಅನ್ನು ಮರೆಮಾಡಬಹುದು.",
        ),
        "brand": (
            "A bank or government name appears outside its configured official domains.",
            "ಬ್ಯಾಂಕ್ ಅಥವಾ ಸರ್ಕಾರದ ಹೆಸರು ಅಧಿಕೃತ ಡೊಮೇನ್ ಹೊರಗೆ ಕಾಣುತ್ತದೆ.",
        ),
        "pattern": (
            "The domain combines verification/login wording with banking or security branding.",
            "ಡೊಮೇನ್‌ನಲ್ಲಿ ಬ್ಯಾಂಕ್ ಅಥವಾ ಭದ್ರತೆ ಹೆಸರಿನೊಂದಿಗೆ ಪರಿಶೀಲನೆ/ಲಾಗಿನ್ ಪದಗಳಿವೆ.",
        ),
    }

    def add(key):
        indicators.append(messages[key][language == "kn"])

    if parsed.is_ip:
        add("ip")
    if domain in DOMAINS["shorteners"]:
        add("short")
    if "xn--" in domain or parsed.unicode_domain != domain:
        add("unicode")
    if len(domain.split(".")) > 4:
        add("subdomain")
    official = any(
        domain == item or domain.endswith("." + item)
        for domains in DOMAINS["organizations"].values()
        for item in domains
    )
    if not official:
        labels = domain.split(".")
        brand_match = any(brand in domain for brand in DOMAINS["brand_terms"])
        typo_match = any(
            0.75 <= SequenceMatcher(None, label, brand).ratio() < 1
            for brand in DOMAINS["brand_terms"]
            for label in labels
            if len(label) >= 4
        )
        if brand_match or typo_match:
            add("brand")
        if any(term in domain for term in ("verify", "login", "kyc", "update")) and any(
            term in domain for term in ("bank", "secure", "account")
        ):
            add("pattern")
    return URLAnalysis(domain=domain, indicators=indicators)
