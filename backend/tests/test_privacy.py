from unittest.mock import AsyncMock

import pytest

from app.agents.scam_agent import AIUnavailable
from app.security.pii_masking import mask_sensitive


def test_masks_sensitive_values_preserves_warning_words():
    text = "Your OTP is 458921. Your mobile number is 9876543210. Email a.person@example.com. password: SecretValue! account: 1234567890123456. PIN 1234 https://example.com/a?token=PrivateSecret#private-fragment"
    result = mask_sensitive(text)
    for secret in (
        "458921",
        "9876543210",
        "a.person@example.com",
        "SecretValue!",
        "1234567890123456",
        "1234",
        "PrivateSecret",
        "private-fragment",
    ):
        assert secret not in result.text
    assert "OTP" in result.text and "mobile number" in result.text
    assert result.count >= 7
    assert mask_sensitive(result.text).text == result.text


def test_masks_tokens_and_kannada_digits():
    result = mask_sensitive("ಒಟಿಪಿ ೧೨೩೪೫೬ ಕಳುಹಿಸಿ. Bearer very-private-token-value. api_key=private-key-value")
    assert "೧೨೩೪೫೬" not in result.text
    assert "very-private-token-value" not in result.text
    assert "private-key-value" not in result.text


@pytest.mark.integration
async def test_ai_boundary_never_receives_original_input(logged_in, capsys):
    api = logged_in
    api.settings.enable_bedrock = True
    api.app.state.agent = AsyncMock()
    api.app.state.agent.analyse.side_effect = AIUnavailable("secret upstream text")
    original = "Please share your OTP 458921 immediately. Contact personal@example.com or 9876543210."
    response = await api.client.post(
        "/api/scan/text", json={"text": original, "language": "en", "consent": True}
    )
    assert response.status_code == 200
    payload = api.app.state.agent.analyse.call_args.args[0].model_dump_json()
    captured = capsys.readouterr()
    for secret in ("458921", "personal@example.com", "9876543210", original, "secret upstream text"):
        assert secret not in payload
        assert secret not in captured.out + captured.err
    assert response.json()["analysis_mode"] == "RULE_BASED"
    assert await api.db.scan_reports.count_documents({}) == 0
    receipts = await api.db.scan_receipts.find({}).to_list()
    assert all("sanitized_text" not in row and "summary" not in row for row in receipts)


@pytest.mark.integration
async def test_no_consent_no_external_calls(logged_in):
    api = logged_in
    api.settings.enable_bedrock = True
    api.app.state.agent = AsyncMock()
    response = await api.client.post(
        "/api/scan/text", json={"text": "Send your OTP immediately", "language": "en", "consent": False}
    )
    assert response.status_code == 200
    assert response.json()["analysis_mode"] == "RULE_BASED"
    assert not response.json()["privacy"]["cloud_processing_used"]
    api.app.state.agent.analyse.assert_not_called()


@pytest.mark.integration
async def test_validation_errors_do_not_echo_input(api):
    from conftest import csrf

    await csrf(api.client)
    response = await api.client.post(
        "/api/auth/register", json={"name": "A", "email": "private@example.com", "password": "SensitiveShort"}
    )
    assert response.status_code == 422
    assert "SensitiveShort" not in response.text
    assert "private@example.com" not in response.text
