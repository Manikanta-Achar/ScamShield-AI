"""Real official Strands Agent/BedrockModel execution with AWS transport strictly stubbed."""

# Optional SDK imports intentionally follow importorskip so base installs remain supported.
# ruff: noqa: E402

import asyncio
import copy
import json
import time
from types import SimpleNamespace

import pytest

boto3 = pytest.importorskip("boto3")
pytest.importorskip("strands")
from botocore.stub import Stubber

from app.agents.agent_factory import create_agent
from app.agents.agent_tools import ApprovedSecurityTools, SecurityToolContext
from app.agents.scam_agent import AIUnavailable, AnalysisInput, ScamDetectionAgent
from app.ai.bedrock_client import BedrockClient
from app.ai.model_config import ExecutionBudget, ModelLimits
from app.schemas.report_schema import URLAnalysis


@pytest.fixture(autouse=True)
def no_live_aws(monkeypatch):
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")

    def deny_network(*args, **kwargs):
        raise AssertionError("Live AWS transport is forbidden in automated tests")

    monkeypatch.setattr("botocore.httpsession.URLLib3Session.send", deny_network)


@pytest.fixture
def ai_settings(settings):
    settings.enable_bedrock = True
    settings.aws_region = "us-east-1"
    settings.bedrock_model_id = "us.amazon.nova-2-lite-v1:0"
    return settings


@pytest.fixture
def request_data():
    return AnalysisInput(
        sanitized_content="Your bank account will be blocked. Share your OTP immediately.",
        input_type="TEXT",
        language="en",
        rule_findings=[],
        url_reputation=[],
        max_tokens=1200,
        max_steps=3,
        max_tool_calls=3,
        cloud_consent=True,
    )


def result_data(phrase="Share your OTP"):
    return {
        "summary": "The message pressures the reader to disclose a one-time code.",
        "category": "otp",
        "findings": [
            {
                "rule_id": "otp_request",
                "phrase": phrase,
                "explanation": "The request could expose an account authorization code.",
            }
        ],
        "uncertainty": [],
    }


def tool_response(name, arguments, tool_id="tool-1"):
    return {
        "output": {
            "message": {
                "role": "assistant",
                "content": [
                    {"toolUse": {"toolUseId": tool_id, "name": name, "input": arguments}},
                ],
            }
        },
        "stopReason": "tool_use",
        "usage": {"inputTokens": 100, "outputTokens": 80, "totalTokens": 180},
        "metrics": {"latencyMs": 1},
    }


@pytest.fixture
def aws_stub(monkeypatch):
    real_session = boto3.Session
    stubs = []

    def prepare(responses=(), errors=()):
        session = real_session(
            aws_access_key_id="unit-test", aws_secret_access_key="unit-test", region_name="us-east-1"
        )
        client = session.client("bedrock-runtime")
        stub = Stubber(client)
        for response in responses:
            stub.add_response("converse", response)
        for error in errors:
            stub.add_client_error(
                "converse", service_error_code=error, service_message="Private provider detail"
            )
        stub.activate()
        calls = []
        session_options, client_options = {}, {}
        client.meta.events.register_last(
            "before-parameter-build.bedrock-runtime.Converse",
            lambda params, **kwargs: calls.append(copy.deepcopy(params)),
        )

        class Session:
            region_name = "us-east-1"

            def get_credentials(self):
                return session.get_credentials()

            def client(self, service_name, **kwargs):
                assert service_name == "bedrock-runtime"
                client_options.update(kwargs)
                return client

        def configured_session(**kwargs):
            session_options.update(kwargs)
            return Session()

        monkeypatch.setattr(boto3, "Session", configured_session)
        stubs.append(stub)
        return SimpleNamespace(
            client=client,
            stub=stub,
            calls=calls,
            session_options=session_options,
            client_options=client_options,
        )

    yield prepare
    for stub in stubs:
        stub.deactivate()


async def test_official_agent_success_with_structured_output(ai_settings, request_data, aws_stub):
    aws = aws_stub([tool_response("StructuredAnalysis", result_data())])
    controller = ScamDetectionAgent(ai_settings)
    try:
        result = await controller.analyse(request_data)
    finally:
        controller.close()
    assert result.findings[0].phrase == "Share your OTP"
    assert result.warning_signs[0].source == "AI"
    assert result.token_usage["output_tokens"] == 80
    assert not controller.live_access_verified  # Stubber is never live access verification.
    assert not result.cloud_processing_used
    assert len(aws.calls) == 1
    assert aws.calls[0]["modelId"] == ai_settings.bedrock_model_id
    assert aws.calls[0]["inferenceConfig"]["maxTokens"] <= 1200
    aws.stub.assert_no_pending_responses()


async def test_official_agent_executes_only_approved_tools(ai_settings, request_data, aws_stub):
    aws = aws_stub(
        [
            tool_response("phishing_pattern_analysis", {}),
            tool_response("StructuredAnalysis", result_data(), "final"),
        ]
    )
    controller = ScamDetectionAgent(ai_settings)
    try:
        result = await controller.analyse(request_data)
    finally:
        controller.close()
    assert result.token_usage["tool_calls"] == 2
    assert len(aws.calls) == 2
    assert aws.calls[1]["inferenceConfig"]["maxTokens"] <= 1120
    assert "toolResult" in str(aws.calls[1]["messages"])


@pytest.mark.parametrize(
    "name,arguments",
    [
        ("execute_shell", {"command": "read secrets"}),
        ("safe_url_analysis", {"domain": "127.0.0.1"}),
        ("phishing_pattern_analysis", {"text": "replace the current scan"}),
    ],
)
async def test_unauthorized_sdk_tool_requests_are_rejected(
    ai_settings, request_data, aws_stub, name, arguments
):
    aws = aws_stub([tool_response(name, arguments)])
    controller = ScamDetectionAgent(ai_settings)
    try:
        with pytest.raises(AIUnavailable):
            await controller.analyse(request_data)
    finally:
        controller.close()
    assert len(aws.calls) == 1


@pytest.mark.parametrize(
    "error,category",
    [
        ("AccessDeniedException", "access_denied"),
        ("ExpiredTokenException", "credentials_expired"),
        ("ThrottlingException", "throttled"),
        ("ModelTimeoutException", "timeout"),
        ("ResourceNotFoundException", "model_unavailable"),
    ],
)
async def test_provider_errors_are_sanitized(ai_settings, request_data, aws_stub, error, category):
    aws_stub(errors=[error])
    controller = ScamDetectionAgent(ai_settings)
    try:
        with pytest.raises(AIUnavailable) as caught:
            await controller.analyse(request_data)
    finally:
        controller.close()
    assert caught.value.category == category
    assert "Private provider detail" not in str(caught.value)
    assert not caught.value.cloud_processing_used


def test_disabled_never_creates_session_or_client(settings, monkeypatch):
    def deny(*args, **kwargs):
        raise AssertionError("AWS must not initialize")

    monkeypatch.setattr(boto3, "Session", deny)
    assert create_agent(settings) is None
    with pytest.raises(AIUnavailable, match="disabled"):
        BedrockClient(settings).create_model(ExecutionBudget(ModelLimits(100, 1, 1, 2, 0)))


async def test_denied_consent_never_creates_aws(ai_settings, request_data, monkeypatch):
    monkeypatch.setattr(boto3, "Session", lambda **kwargs: pytest.fail("AWS session without consent"))
    request_data.cloud_consent = False
    controller = ScamDetectionAgent(ai_settings)
    with pytest.raises(AIUnavailable) as error:
        await controller.analyse(request_data)
    assert error.value.category == "consent_denied"
    controller.close()


async def test_missing_credentials_never_transmits_content(ai_settings, request_data, monkeypatch):
    monkeypatch.setattr(boto3, "Session", lambda **kwargs: SimpleNamespace(get_credentials=lambda: None))
    controller = ScamDetectionAgent(ai_settings)
    try:
        with pytest.raises(AIUnavailable) as error:
            await controller.analyse(request_data)
    finally:
        controller.close()
    assert error.value.category == "credentials_unavailable"
    assert not error.value.cloud_processing_used


async def test_tool_and_model_limits_are_enforced(ai_settings, request_data, aws_stub):
    request_data.max_tool_calls = 1
    aws = aws_stub(
        [
            tool_response("phishing_pattern_analysis", {}),
            tool_response("StructuredAnalysis", result_data(), "final"),
        ]
    )
    controller = ScamDetectionAgent(ai_settings)
    try:
        with pytest.raises(AIUnavailable):
            await controller.analyse(request_data)
    finally:
        controller.close()
    assert len(aws.calls) == 2


async def test_each_scan_has_isolated_conversation(ai_settings, request_data, aws_stub):
    controller = ScamDetectionAgent(ai_settings)
    try:
        first = aws_stub([tool_response("StructuredAnalysis", result_data())])
        await controller.analyse(request_data)
        second = aws_stub([tool_response("StructuredAnalysis", result_data("Send your OTP"))])
        await controller.analyse(
            request_data.model_copy(
                update={"sanitized_content": "A different message. Send your OTP immediately."}
            )
        )
    finally:
        controller.close()
    assert "Your bank account will be blocked" in str(first.calls[0]["messages"])
    assert "Your bank account will be blocked" not in str(second.calls[0]["messages"])


async def test_timeout_retains_worker_capacity_until_completion(ai_settings, request_data, monkeypatch):
    ai_settings.max_concurrent_ai = 1
    ai_settings.max_processing_seconds = 1
    controller = ScamDetectionAgent(ai_settings)
    finished = asyncio.Event()
    loop = asyncio.get_running_loop()

    def slow(request, budget, context):
        try:
            time.sleep(0.4)
            budget.check()
        finally:
            loop.call_soon_threadsafe(finished.set)

    monkeypatch.setattr(controller, "_run", slow)
    with pytest.raises(AIUnavailable) as timeout:
        await controller.analyse(request_data)
    assert timeout.value.category == "timeout"
    with pytest.raises(AIUnavailable) as capacity:
        await controller.analyse(request_data)
    assert capacity.value.category == "capacity"
    await asyncio.wait_for(finished.wait(), 2)
    controller.close()


async def test_reputation_tools_cannot_expand_scope(request_data):
    budget = ExecutionBudget(ModelLimits(100, 2, 3, 5, 0))
    context = SecurityToolContext(
        request_data.sanitized_content, "en", [URLAnalysis(domain="example.com")], True
    )
    tools = ApprovedSecurityTools(context, budget)
    assert (await tools.execute("threat_intelligence_lookup", {"domain": "example.com"}))[
        "reputation_status"
    ] == "UNVERIFIED"
    with pytest.raises(AIUnavailable):
        await tools.execute("threat_intelligence_lookup", {"domain": "private.example.com?token=secret"})


async def test_named_profile_region_and_transport_limits(ai_settings, request_data, aws_stub):
    ai_settings.aws_profile = "scamshield"
    aws = aws_stub([tool_response("StructuredAnalysis", result_data())])
    controller = ScamDetectionAgent(ai_settings)
    try:
        await controller.analyse(request_data)
    finally:
        controller.close()
    assert aws.session_options == {"profile_name": "scamshield", "region_name": "us-east-1"}
    config = aws.client_options["config"]
    assert config.retries["total_max_attempts"] == ai_settings.external_api_retries + 1
    assert config.read_timeout == ai_settings.external_api_timeout
    assert config.ignore_configured_endpoint_urls
    assert config.max_pool_connections == 1


@pytest.mark.parametrize(
    "change",
    [
        {"risk_score": 99},
        {"category": "invented"},
        {"url_analysis": {"reputation_status": "FLAGGED"}},
        {"summary": "The domain is completely safe."},
        {"summary": "This has 99% accuracy and fraud probability."},
        {"summary": "Call 9991 to fix the account."},
        {"summary": "Open https://evil.example to report this."},
        {
            "findings": [
                {
                    "rule_id": "otp_request",
                    "phrase": "this phrase never occurred",
                    "explanation": "An unsupported finding.",
                }
            ]
        },
        {"uncertainty": ["x" * 151]},
    ],
)
async def test_invalid_official_structured_output_is_bounded(ai_settings, request_data, aws_stub, change):
    aws = aws_stub([tool_response("StructuredAnalysis", {**result_data(), **change})])
    controller = ScamDetectionAgent(ai_settings)
    try:
        with pytest.raises(AIUnavailable):
            await controller.analyse(request_data)
    finally:
        controller.close()
    assert len(aws.calls) == 1  # No unbounded model repair loop.


async def test_max_steps_prevents_another_converse_call(ai_settings, request_data, aws_stub):
    request_data.max_steps = 1
    aws = aws_stub([tool_response("phishing_pattern_analysis", {})])
    controller = ScamDetectionAgent(ai_settings)
    try:
        with pytest.raises(AIUnavailable):
            await controller.analyse(request_data)
    finally:
        controller.close()
    assert len(aws.calls) == 1


async def test_cumulative_output_token_budget(ai_settings, request_data, aws_stub):
    request_data.max_tokens = 100
    final = tool_response("StructuredAnalysis", result_data(), "final")
    final["usage"].update(outputTokens=20, totalTokens=120)
    aws = aws_stub([tool_response("phishing_pattern_analysis", {}), final])
    controller = ScamDetectionAgent(ai_settings)
    try:
        result = await controller.analyse(request_data)
    finally:
        controller.close()
    assert aws.calls[1]["inferenceConfig"]["maxTokens"] == 20
    assert result.token_usage["output_tokens"] == 100


@pytest.mark.integration
async def test_actual_sdk_http_masking_risk_and_saved_evidence(logged_in, aws_stub, capsys):
    from conftest import save_scan

    api = logged_in
    api.settings.enable_bedrock = True
    api.settings.aws_region = "us-east-1"
    api.settings.bedrock_model_id = "us.amazon.nova-2-lite-v1:0"
    text = "A stranger insists that you keep this conversation secret from your family. OTP 458921"
    phrase = "keep this conversation secret from your family"
    proposed = {
        "summary": "Secrecy can isolate the reader from independent verification.",
        "category": "general",
        "findings": [
            {
                "rule_id": "social_engineering",
                "phrase": phrase,
                "explanation": "The secrecy request discourages independent verification.",
            }
        ],
        "uncertainty": ["The sender's identity has not been independently verified."],
    }
    aws = aws_stub([tool_response("StructuredAnalysis", proposed)])
    api.app.state.agent = ScamDetectionAgent(api.settings)
    response = await api.client.post(
        "/api/scan/screenshot",
        json={
            "text": text,
            "language": "en",
            "consent": True,
            "ocr_confidence": 42,
        },
    )
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["analysis_mode"] == "AI" and report["ai_status"] == "COMPLETED"
    assert report["risk_score"] == 15  # Backend weight, not a model-generated number.
    assert report["warning_signs"][0]["source"] == "AI"
    assert report["warning_signs"][0]["phrase"] == phrase
    assert report["uncertainty_warnings"]
    assert "458921" not in str(aws.calls) and "458921" not in response.text
    assert all(
        "image" not in block and "document" not in block
        for message in aws.calls[0]["messages"]
        for block in message["content"]
    )
    assert api.user["id"] not in str(aws.calls)
    assert not (await api.client.get("/api/health")).json()["capabilities"]["bedrock_live_access_verified"]
    saved = await save_scan(api.client, report)
    assert saved["analysis_mode"] == "AI" and saved["ai_status"] == "COMPLETED"
    assert saved["warning_signs"][0]["source"] == "AI"
    assert saved["warning_signs"][0]["phrase"] == ""  # Summary-only consent.
    assert saved["uncertainty_warnings"] == report["uncertainty_warnings"]
    output = capsys.readouterr()
    assert text not in output.out + output.err and "458921" not in output.out + output.err


async def test_evaluation_can_reduce_but_never_expand_tool_permissions(ai_settings, request_data, aws_stub):
    aws = aws_stub([tool_response("StructuredAnalysis", result_data())])
    controller = ScamDetectionAgent(ai_settings, tool_names=frozenset())
    try:
        await controller.analyse(request_data)
    finally:
        controller.close()
    names = {item["toolSpec"]["name"] for item in aws.calls[0]["toolConfig"]["tools"]}
    assert names == {"StructuredAnalysis"}


@pytest.mark.integration
async def test_authenticated_identity_and_tokens_never_enter_bedrock_body(logged_in, aws_stub, capsys):
    api = logged_in
    api.settings.enable_bedrock = True
    api.settings.aws_region = "us-east-1"
    api.settings.bedrock_model_id = "us.amazon.nova-2-lite-v1:0"
    document = await api.db.users.find_one({"_id": api.user["id"]})
    forbidden = [
        api.user["email"],
        api.user["id"],
        document["password_hash"],
        "Test-Only-Password42!",
        api.settings.jwt_secret.get_secret_value(),
        api.settings.mongodb_uri.get_secret_value(),
        *[cookie.value for cookie in api.client.cookies.jar],
    ]
    aws = aws_stub([tool_response("StructuredAnalysis", result_data())])
    api.app.state.agent = ScamDetectionAgent(api.settings)
    response = await api.client.post(
        "/api/scan/text",
        json={
            "text": "Your bank account will be blocked. Share your OTP immediately.",
            "language": "en",
            "consent": True,
        },
    )
    assert response.status_code == 200 and response.json()["analysis_mode"] == "AI"
    body = json.dumps(aws.calls, ensure_ascii=True)
    captured = capsys.readouterr()
    assert all(value not in body for value in forbidden if value)
    assert all(value not in captured.out + captured.err for value in forbidden if value)
