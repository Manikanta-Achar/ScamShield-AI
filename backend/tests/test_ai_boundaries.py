import asyncio
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.agents.scam_agent import AIUnavailable, AnalysisInput
from app.ai.model_config import ExecutionBudget, ModelLimits
from app.ai.response_validator import validate_structured_response
from app.security.jwt_handler import decode_token
from app.services.language_service import detect_language, input_warnings
from app.services.report_service import ReportService
from app.services.scam_service import ScamService


def request_for(text, language="en"):
    return AnalysisInput(
        sanitized_content=text,
        input_type="TEXT",
        language=language,
        rule_findings=[],
        url_reputation=[],
        max_tokens=1200,
        max_steps=3,
        max_tool_calls=3,
        cloud_consent=True,
    )


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Your bank account statement is ready", "en"),
        ("ನಿಮ್ಮ ಖಾತೆ ನಿರ್ಬಂಧ ಆಗುತ್ತದೆ", "kn"),
        ("ನಿಮ್ಮ ಖಾತೆ please share OTP immediately", "mixed"),
        ("nimma khate takshana kaluhisi", "kn-Latn"),
        ("?", "unknown"),
    ],
)
def test_language_detection_is_separate_from_explanation_language(text, expected):
    assert detect_language(text) == expected


def test_kannada_explanation_requires_kannada_and_exact_evidence():
    request = request_for("ನಿಮ್ಮ ಒಟಿಪಿ ಕಳುಹಿಸಿ", "kn")
    value = {
        "summary": "ಇದು ಒಟಿಪಿ ಕೇಳುವ ಸಂದೇಶವಾಗಿದೆ.",
        "category": "otp",
        "findings": [
            {"rule_id": "otp_request", "phrase": "ಒಟಿಪಿ ಕಳುಹಿಸಿ", "explanation": "ಈ ಬೇಡಿಕೆ ಖಾತೆಗೆ ಅಪಾಯ ತರಬಹುದು."}
        ],
    }
    result = validate_structured_response(value, request)
    assert result.findings[0].phrase == "ಒಟಿಪಿ ಕಳುಹಿಸಿ"
    with pytest.raises(AIUnavailable):
        validate_structured_response({**value, "summary": "Only English returned"}, request)
    value["findings"][0]["explanation"] = "Only English evidence explanation"
    with pytest.raises(AIUnavailable):
        validate_structured_response(value, request)


def test_recording_telemetry_fails_closed(monkeypatch):
    from opentelemetry import trace

    from app.ai.private_telemetry import configure_private_telemetry

    monkeypatch.setattr(trace, "get_tracer_provider", lambda: object())
    with pytest.raises(AIUnavailable) as error:
        configure_private_telemetry()
    assert error.value.category == "privacy_configuration"
    assert not error.value.cloud_processing_used


@pytest.mark.parametrize("content,signal", [
    ("Your bank account will be blocked. Complete KYC verification immediately.", "suspension"),
    ("Please share your OTP immediately to restore access.", "otp_request"),
    ("Enter your UPI PIN to receive the refund immediately.", "upi_pin"),
    ("This job offer requires a registration fee. Pay now for work from home.", "payment_demand"),
    ("You have won the lottery. Claim your prize and pay a fee immediately.", "reward"),
    ("Police digital arrest notice: transfer money immediately.", "government_identity"),
    ("ನಿಮ್ಮ ಖಾತೆ please share your OTP immediately", "otp_request"),
])
def test_synthetic_scam_families_have_grounded_signals(content, signal):
    from app.services.phishing_service import find_indicators
    from app.services.risk_service import assess_risk

    findings = find_indicators(content, "en")
    assert signal in {item["id"] for item in findings}
    assert all(item["evidence"].phrase in content for item in findings)
    risk, score = assess_risk(findings, [], content)
    assert risk in {"MEDIUM", "HIGH"} and 0 <= score <= 100


def test_cancelled_budget_prevents_tools_and_transport():
    budget = ExecutionBudget(ModelLimits(100, 2, 2, 5, 1))
    budget.before_parameters({})
    budget.before_send()
    budget.cancel()
    for operation in (budget.tool_call, budget.model_call, budget.before_send):
        with pytest.raises(AIUnavailable):
            operation()
    assert budget.network_attempts == 1 and budget.transmitted


def test_actual_attempt_and_provider_caps():
    budget = ExecutionBudget(ModelLimits(100, 1, 1, 5, 1))
    budget.before_parameters({})
    budget.before_send()
    budget.before_send()
    with pytest.raises(AIUnavailable):
        budget.before_send()
    assert budget.network_attempts == 2
    other = ExecutionBudget(ModelLimits(100, 1, 1, 5, 0))
    other.before_parameters({})
    with pytest.raises(AIUnavailable):
        other.before_parameters({})


async def test_local_consent_fallback_never_calls_external_services(settings):
    settings.enable_bedrock = settings.enable_url_reputation = True
    agent, reputation, limiter = AsyncMock(), AsyncMock(), AsyncMock()
    service = ScamService(settings, agent, reputation, asyncio.Semaphore(1), limiter)
    report = await service.analyse(
        content="Share your OTP immediately. https://example.com/",
        input_type="TEXT",
        language="en",
        consent=False,
        user_id="synthetic",
    )
    assert report.ai_status == "CONSENT_DENIED" and report.analysis_mode == "RULE_BASED"
    assert not report.privacy.cloud_processing_used and not report.privacy.reputation_lookup_used
    agent.analyse.assert_not_called()
    reputation.lookup.assert_not_called()
    limiter.check.assert_not_called()


async def test_ai_cannot_remove_or_double_count_deterministic_signals(settings):
    settings.enable_bedrock = True
    text = "Your bank account will be blocked within 2 hours. Share your OTP immediately."
    agent = AsyncMock()
    # The structured adapter carries no authoritative risk; the service still recomputes it.
    value = {
        "summary": "The message requests a code under pressure.",
        "category": "otp",
        "findings": [
            {
                "rule_id": "otp_request",
                "phrase": "Share your OTP",
                "explanation": "Requests an authorization code.",
            },
            {"rule_id": "otp_request", "phrase": "Share your OTP", "explanation": "Same signal repeated."},
        ],
    }
    agent.analyse.return_value = validate_structured_response(value, request_for(text))
    service = ScamService(settings, agent, AsyncMock(), asyncio.Semaphore(1), AsyncMock())
    kwargs = dict(content=text, input_type="TEXT", language="en", user_id="synthetic")
    local = await service.analyse(**kwargs, consent=False)
    result = await service.analyse(**kwargs, consent=True)
    assert result.analysis_mode == "AI"
    assert result.risk_level == local.risk_level == "HIGH"
    assert result.risk_score == local.risk_score
    assert len(result.warning_signs) == len(local.warning_signs)


@pytest.mark.parametrize("transmitted", [False, True])
async def test_fallback_reports_actual_transmission_and_status(settings, transmitted):
    settings.enable_bedrock = True
    agent = AsyncMock()
    agent.analyse.side_effect = AIUnavailable("upstream-private-error", cloud_processing_used=transmitted)
    service = ScamService(settings, agent, AsyncMock(), asyncio.Semaphore(1), AsyncMock())
    report = await service.analyse(
        content="Send your password immediately.",
        input_type="TEXT",
        language="en",
        consent=True,
        user_id="synthetic",
    )
    assert report.ai_status == "UNAVAILABLE" and report.analysis_mode == "RULE_BASED"
    assert report.privacy.cloud_processing_used == transmitted
    assert "upstream-private-error" not in report.model_dump_json()


async def test_short_low_ocr_text_returns_unknown_and_uncertainty(settings):
    service = ScamService(settings, None, AsyncMock(), asyncio.Semaphore(1), AsyncMock())
    report = await service.analyse(
        content="meeting later",
        input_type="SCREENSHOT",
        language="en",
        consent=True,
        user_id="synthetic",
        ocr_confidence=30,
    )
    assert report.risk_level == "UNKNOWN" and report.risk_score is None
    assert any("OCR" in warning for warning in report.uncertainty_warnings)


async def test_receipt_bounds_multilingual_metadata(settings):
    service = ScamService(settings, None, AsyncMock(), asyncio.Semaphore(1), AsyncMock())
    report = await service.analyse(
        content="nimma khate takshana",
        input_type="SCREENSHOT",
        language="kn",
        consent=True,
        user_id="synthetic",
        ocr_confidence=30,
    )
    # Astral characters consume four UTF-8 bytes each; exercise the maximum AI warning projection.
    report.uncertainty_warnings = input_warnings("nimma khate takshana", "kn", 30) + ["\U0001f50e" * 150] * 3
    report.token_usage = {
        "input_tokens": 100000,
        "output_tokens": 4000,
        "model_calls": 5,
        "tool_calls": 5,
        "request_attempts": 15,
    }
    receipts = ReportService(SimpleNamespace(), settings)
    receipts.repo = AsyncMock()
    issued = await receipts.issue(report, "a" * 36)
    assert len(issued.save_token) < 6000
    claims = decode_token(issued.save_token, settings, "report")
    assert claims["uncertainty_warnings"] == report.uncertainty_warnings


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_smoke_script_refuses_without_live_opt_in(monkeypatch):
    script = load_module("smoke_bedrock", Path(__file__).resolve().parents[1] / "scripts/smoke_bedrock.py")
    monkeypatch.setattr(script, "Settings", lambda: pytest.fail("Settings read before explicit opt-in"))
    with pytest.raises(SystemExit) as error:
        script.main([])
    assert error.value.code == 2


def test_evaluation_mapping_masking_and_metrics(tmp_path):
    pytest.importorskip("sklearn")
    evaluation = Path(__file__).resolve().parents[2] / "evaluation"
    preprocess = load_module("preprocess_dataset", evaluation / "preprocess_dataset.py")
    runner = load_module("evaluate_model", evaluation / "evaluate_model.py")
    metrics = load_module("calculate_metrics", evaluation / "calculate_metrics.py")
    source = tmp_path / "synthetic.tsv"
    source.write_text(
        "scam\tShare your OTP 458921 immediately\ngenuine\tA routine meeting reminder\n", encoding="utf-8"
    )
    rows = list(
        preprocess.records(
            source,
            text_column="1",
            label_column="0",
            positive_labels=["scam"],
            negative_labels=["genuine"],
            delimiter="\t",
            header=False,
        )
    )
    assert [row["label"] for row in rows] == [1, 0] and "458921" not in json.dumps(rows)
    with pytest.raises(ValueError, match="Unmapped"):
        list(
            preprocess.records(
                source,
                text_column="1",
                label_column="0",
                positive_labels=["spam"],
                negative_labels=["ham"],
                delimiter="\t",
                header=False,
            )
        )
    predictions = list(runner.evaluate(rows))
    assert all("content" not in row for row in predictions)
    result = metrics.calculate_metrics(
        [
            {"label": 1, "prediction": 1, "latency_ms": 10},
            {"label": 0, "prediction": 1, "latency_ms": 20},
            {"label": 1, "prediction": 0, "latency_ms": 30},
            {"label": 0, "prediction": 0, "latency_ms": 40},
            {"label": 1, "prediction": None, "latency_ms": 50},
        ]
    )
    assert result["accuracy"] == 0.4 and result["precision"] == 0.5
    assert result["recall"] == pytest.approx(1 / 3) and result["f1"] == 0.4
    assert result["decided_metrics"]["accuracy"] == 0.5
    assert result["coverage"] == 0.8 and result["accuracy_counting_abstentions_incorrect"] == 0.4
    assert result["false_positives"] == result["false_negatives"] == 1
    assert result["mean_latency_ms"] == 30 and result["p95_latency_ms"] == 50
