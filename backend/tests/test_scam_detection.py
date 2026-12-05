from unittest.mock import AsyncMock

import pytest
from conftest import scan

from app.agents.scam_agent import AIUnavailable

pytestmark = pytest.mark.integration


async def test_scan_grounded_schema_no_automatic_storage(logged_in):
    report = await scan(logged_in.client)
    assert report["analysis_mode"] == "RULE_BASED" and report["risk_level"] == "HIGH"
    assert report["risk_score"] <= 100
    assert all(e["phrase"] in report["sanitized_text"] for e in report["warning_signs"])
    assert not report["privacy"]["cloud_processing_used"]
    assert not report["privacy"]["raw_data_stored"] and not report["privacy"]["report_saved"]
    assert await logged_in.db.scan_reports.count_documents({}) == 0


async def test_kannada_screenshot_and_url(logged_in):
    response = await logged_in.client.post(
        "/api/scan/screenshot",
        json={
            "text": "ಈಗಲೇ ನಿಮ್ಮ ಒಟಿಪಿ ಕಳುಹಿಸಿ. ಖಾತೆ ನಿರ್ಬಂಧ ಆಗುತ್ತದೆ.",
            "language": "kn",
            "consent": True,
            "ocr_confidence": 82.5,
        },
    )
    assert response.status_code == 200
    assert response.json()["input_type"] == "SCREENSHOT"
    assert "ಪರಿಶೀಲಿಸಿ" in response.json()["summary"]
    response = await logged_in.client.post(
        "/api/scan/url",
        json={"url": "https://sbi.verify-bank.example/kyc?token=private", "language": "en", "consent": True},
    )
    assert response.status_code == 200
    assert "private" not in response.json()["sanitized_text"]
    assert response.json()["url_analysis"][0]["reputation_status"] == "UNVERIFIED"


async def test_rejects_original_image_uploads_and_unknown_fields(logged_in):
    response = await logged_in.client.post(
        "/api/scan/screenshot", files={"image": ("screenshot.png", b"private-image", "image/png")}
    )
    assert response.status_code == 415
    response = await logged_in.client.post(
        "/api/scan/screenshot",
        json={"text": "Screenshot text", "language": "en", "consent": True, "image": "base64-original"},
    )
    assert response.status_code == 422


async def test_aws_failure_explicit_fallback_and_503(logged_in):
    api = logged_in
    api.settings.enable_bedrock = True
    api.app.state.agent = AsyncMock()
    api.app.state.agent.analyse.side_effect = AIUnavailable("AWS failed", cloud_processing_used=True)
    report = await scan(api.client)
    assert report["analysis_mode"] == "RULE_BASED"
    assert report["privacy"]["cloud_processing_used"]
    api.settings.enable_rule_based_fallback = False
    response = await api.client.post(
        "/api/scan/text",
        json={"text": "Please share your OTP immediately", "language": "en", "consent": True},
    )
    assert response.status_code == 503
    assert "AWS failed" not in response.text


async def test_scan_rate_limit_and_body_size(logged_in):
    api = logged_in
    api.settings.rate_limit_per_minute = 1
    await scan(api.client)
    response = await api.client.post(
        "/api/scan/text", json={"text": "Another message for checking", "language": "en", "consent": True}
    )
    assert response.status_code == 429
    response = await api.client.post(
        "/api/scan/text", content=b"x" * 70000, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413
