from app.services.phishing_service import find_indicators
from app.services.risk_service import assess_risk


def test_combined_evidence_high_risk():
    content = "Your bank account will be blocked within 2 hours. Share your OTP immediately."
    findings = find_indicators(content, "en")
    risk, score = assess_risk(findings, [], content)
    assert risk == "HIGH" and 60 <= score <= 100
    assert all(f["evidence"].phrase in content for f in findings)


def test_otp_and_bank_context_are_not_automatically_scams():
    content = "Your bank will never ask you to share your OTP. Do not share your password. Please verify any concerns directly with your bank."
    findings = find_indicators(content, "en")
    assert not {f["id"] for f in findings} & {"otp_request", "password_request"}
    assert assess_risk(findings, [], content) == ("LOW", 0)


def test_insufficient_evidence_unknown():
    assert assess_risk([], [], "Hello there") == ("UNKNOWN", None)


def test_browser_masked_otp_request_remains_grounded():
    content = "Your bank account will be blocked within 2 hours. Share your [OTP_MASKED] immediately."
    findings = find_indicators(content, "en")
    assert "otp_request" in {item["id"] for item in findings}
    assert assess_risk(findings, [], content)[0] == "HIGH"
    assert all(item["evidence"].phrase in content for item in findings)


def test_kannada_evidence():
    content = "ಈಗಲೇ ನಿಮ್ಮ ಒಟಿಪಿ ಕಳುಹಿಸಿ. ಖಾತೆ ನಿರ್ಬಂಧ ಆಗುತ್ತದೆ. ನೋಂದಣಿ ಶುಲ್ಕ ಪಾವತಿಸಿ."
    findings = find_indicators(content, "kn")
    assert "otp_request" in {f["id"] for f in findings}
    risk, score = assess_risk(findings, [], content)
    assert risk == "HIGH"
