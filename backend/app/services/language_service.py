import re

CATEGORY_LABELS = {
    "general": ("General Review", "ಸಾಮಾನ್ಯ ಪರಿಶೀಲನೆ"),
    "banking": ("Banking / KYC Scam", "ಬ್ಯಾಂಕಿಂಗ್ / ಕೆವೈಸಿ ವಂಚನೆ"),
    "otp": ("OTP Theft", "ಒಟಿಪಿ ಕಳವು"),
    "credential": ("Credential Phishing", "ಗುಪ್ತಮಾಹಿತಿ ಫಿಶಿಂಗ್"),
    "upi": ("UPI Fraud", "ಯುಪಿಐ ವಂಚನೆ"),
    "job": ("Fake Job Offer", "ನಕಲಿ ಉದ್ಯೋಗ ಆಫರ್"),
    "lottery": ("Lottery / Reward Scam", "ಲಾಟರಿ / ಬಹುಮಾನ ವಂಚನೆ"),
    "payment": ("Suspicious Payment", "ಅನುಮಾನಾಸ್ಪದ ಪಾವತಿ"),
    "impersonation": ("Authority Impersonation", "ಅಧಿಕಾರದ ಸೋಗು"),
}


def category_label(category: str, language: str) -> str:
    return CATEGORY_LABELS.get(category, CATEGORY_LABELS["general"])[language == "kn"]


def detect_language(text: str) -> str:
    kannada = len(re.findall(r"[\u0c80-\u0cff]", text))
    words = re.findall(r"[a-zA-Z]{2,}", re.sub(r"\[[A-Z_]+\]|https?://\S+", "", text))
    if kannada:
        return "mixed" if len(words) >= 3 else "kn"
    romanized = {word.casefold() for word in words} & {
        "nimma",
        "khate",
        "kaluhisi",
        "hanchikolli",
        "takshana",
        "hana",
        "padeyiri",
    }
    if len(romanized) >= 2:
        return "kn-Latn"
    return "en" if len(words) >= 2 else "unknown"


def input_warnings(text: str, language: str, ocr_confidence=None) -> list[str]:
    warnings = []
    if ocr_confidence is not None and ocr_confidence < 60:
        warnings.append(
            "OCR confidence is low; correct the extracted text and scan again."
            if language == "en"
            else "ಒಸಿಆರ್ ವಿಶ್ವಾಸ ಕಡಿಮೆ; ಪಡೆದ ಪಠ್ಯವನ್ನು ಸರಿಪಡಿಸಿ ಮತ್ತೆ ಪರಿಶೀಲಿಸಿ."
        )
    if len(text.strip()) < 30:
        warnings.append(
            "The input is short; important context may be missing."
            if language == "en"
            else "ಪಠ್ಯ ಚಿಕ್ಕದಾಗಿದೆ; ಅಗತ್ಯ ಸಂದರ್ಭ ಇಲ್ಲದಿರಬಹುದು."
        )
    if detect_language(text) == "kn-Latn":
        warnings.append(
            "Romanized Kannada detection is heuristic; interpretation may be uncertain."
            if language == "en"
            else "ಇಂಗ್ಲಿಷ್ ಅಕ್ಷರಗಳ ಕನ್ನಡ ಗುರುತಿಸುವಿಕೆ ಅಂದಾಜು; ಅರ್ಥೈಸುವಿಕೆಯಲ್ಲಿ ಅನಿಶ್ಚಿತತೆ ಇರಬಹುದು."
        )
    return warnings


SUMMARIES = {
    "en": {
        "HIGH": "Multiple strong warning signs were found by deterministic rules. Verify independently before acting.",
        "MEDIUM": "The rules found suspicious requests or URL patterns. Review the evidence and verify independently.",
        "LOW": "The rules found limited or no strong warning signs. This does not establish that the content is safe.",
        "UNKNOWN": "There is insufficient evidence for a reliable rule-based classification. Verify the context independently.",
    },
    "kn": {
        "HIGH": "ನಿಯಮಗಳ ಪರಿಶೀಲನೆಯಲ್ಲಿ ಹಲವು ಬಲವಾದ ಎಚ್ಚರಿಕೆಗಳು ಕಂಡಿವೆ. ಕ್ರಮ ಕೈಗೊಳ್ಳುವ ಮೊದಲು ಸ್ವತಂತ್ರವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
        "MEDIUM": "ಅನುಮಾನಾಸ್ಪದ ಬೇಡಿಕೆ ಅಥವಾ ಕೊಂಡಿಯ ಲಕ್ಷಣಗಳು ಕಂಡಿವೆ. ಸಾಕ್ಷ್ಯವನ್ನು ನೋಡಿ ಸ್ವತಂತ್ರವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
        "LOW": "ಕೆಲವು ಅಥವಾ ಯಾವುದೇ ಬಲವಾದ ಎಚ್ಚರಿಕೆ ಕಂಡಿಲ್ಲ. ಇದರಿಂದ ವಿಷಯ ಸುರಕ್ಷಿತವೆಂದು ಖಚಿತವಾಗುವುದಿಲ್ಲ.",
        "UNKNOWN": "ನಿಯಮಾಧಾರಿತ ನಿರ್ಧಾರಕ್ಕೆ ಸಾಕಷ್ಟು ಸಾಕ್ಷ್ಯವಿಲ್ಲ. ಸಂದರ್ಭವನ್ನು ಸ್ವತಂತ್ರವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
    },
}


def report_category(findings: list[dict], language: str) -> str:
    ids = {f["id"] for f in findings}
    categories = [
        ("upi_pin" in ids, "UPI Fraud", "ಯುಪಿಐ ವಂಚನೆ"),
        ("otp_request" in ids and "bank_identity" in ids, "Banking Phishing", "ಬ್ಯಾಂಕಿಂಗ್ ಫಿಶಿಂಗ್"),
        ("job_context" in ids and "payment_demand" in ids, "Fake Job Offer", "ನಕಲಿ ಉದ್ಯೋಗ ಆಫರ್"),
        ("reward" in ids, "Lottery / Reward Scam", "ಲಾಟರಿ / ಬಹುಮಾನ ವಂಚನೆ"),
        ("password_request" in ids, "Credential Phishing", "ಗುಪ್ತಮಾಹಿತಿ ಫಿಶಿಂಗ್"),
        ("otp_request" in ids, "OTP Theft", "ಒಟಿಪಿ ಕಳವು"),
        ("bank_identity" in ids and "suspension" in ids, "Banking / KYC Scam", "ಬ್ಯಾಂಕಿಂಗ್ / ಕೆವೈಸಿ ವಂಚನೆ"),
        ("government_identity" in ids and "payment_demand" in ids, "Authority Impersonation", "ಅಧಿಕಾರದ ಸೋಗು"),
        ("payment_demand" in ids, "Suspicious Payment", "ಅನುಮಾನಾಸ್ಪದ ಪಾವತಿ"),
    ]
    for matched, english, kannada in categories:
        if matched:
            return kannada if language == "kn" else english
    return "ಸಾಮಾನ್ಯ ಪರಿಶೀಲನೆ" if language == "kn" else "General Review"
