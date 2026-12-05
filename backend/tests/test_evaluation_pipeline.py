import importlib
import json
import sys
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("sklearn")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "evaluation"))
preparation = importlib.import_module("prepare_benchmarks")
metrics = importlib.import_module("calculate_metrics")
runner = importlib.import_module("run_benchmarks")


def test_label_conflicts_masking_and_unknown_retained():
    frame = pd.DataFrame(
        {
            "message": [
                "Share OTP 458921 immediately",
                "Share OTP 123456 immediately",
                "Same content",
                "Same content",
                "",
                "x" * 10001,
            ],
            "label": ["smishing", "smishing", "ham", "smishing", "ham", "ham"],
        }
    )
    result, counts = preparation.prepare_frame(
        frame,
        dataset="synthetic",
        content_column="message",
        label_column="label",
        positive_labels={"smishing"},
        negative_labels={"ham"},
        task="sms_smishing",
    )
    assert (
        counts["duplicates_removed"] == 1
        and counts["conflicting_label_rows"] == 2
        and counts["missing_rows"] == 1
    )
    assert counts["policy_rejections"] == 1
    assert not any(value in result.to_json() for value in ("458921", "123456"))
    assert len(result) == 2 and result["input_valid"].tolist().count(False) == 1


def test_deterministic_split_disjoint_and_no_relabel():
    frame = pd.DataFrame(
        {
            "message": [f"Synthetic independent content {index}" for index in range(100)],
            "label": ["spam" if index % 2 else "ham" for index in range(100)],
        }
    )
    prepared, _ = preparation.prepare_frame(
        frame,
        dataset="synthetic",
        content_column="message",
        label_column="label",
        positive_labels={"spam"},
        negative_labels={"ham"},
        task="spam_proxy",
    )
    first, holdout = preparation.held_out_split(prepared, seed=42, maximum=20)
    again, same = preparation.held_out_split(prepared, seed=42, maximum=20)
    assert set(first["content_hash"]).isdisjoint(holdout["content_hash"])
    assert first.to_dict("records") == again.to_dict("records") and holdout.to_dict(
        "records"
    ) == same.to_dict("records")
    assert (prepared["label"] == prepared["source_label"].map({"spam": 1, "ham": 0})).all()


def test_abstentions_reduce_primary_accuracy_and_positive_recall(tmp_path):
    rows = [
        {"label": 1, "prediction": 1, "latency_ms": 10},
        {"label": 1, "prediction": None, "latency_ms": 20},
        {"label": 0, "prediction": 0, "latency_ms": 30},
        {"label": 0, "prediction": None, "latency_ms": 40},
    ]
    result = metrics.calculate_metrics(rows)
    assert result["accuracy"] == 0.5 and result["recall"] == 0.5 and result["coverage"] == 0.5
    assert result["decided_metrics"]["accuracy"] == 1
    assert sum(sum(row) for row in result["confusion_matrix"]) == 4
    assert result["false_negative_rate_including_abstentions"] == 0.5
    metrics.plot_confusion(result, tmp_path / "matrix.png", "Synthetic arithmetic test")
    assert (tmp_path / "matrix.png").stat().st_size > 1000


@pytest.mark.parametrize(
    "allow,maximum,budget", [(False, 1, 1), (True, 11, 1), (True, 0, 1), (True, 10, 0.001)]
)
def test_live_evaluation_requires_explicit_bounded_cost_plan(settings, allow, maximum, budget):
    settings.enable_bedrock = True
    settings.aws_region = "us-east-1"
    settings.bedrock_model_id = "us.amazon.nova-2-lite-v1:0"
    with pytest.raises(ValueError):
        runner.validate_live_plan(
            allow_live=allow,
            maximum=maximum,
            budget_usd=budget,
            input_rate=0.3,
            output_rate=2.5,
            settings=settings,
        )


def test_read_only_aws_diagnostic_reports_missing_profile_without_inference():
    import importlib.util

    path = Path(__file__).resolve().parents[1] / "scripts/verify_aws.py"
    spec = importlib.util.spec_from_file_location("verify_aws", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    class ProfileNotFound(Exception):
        pass

    def missing(**kwargs):
        raise ProfileNotFound("Private diagnostic text must not be emitted")

    result = module.verify(
        profile="scamshield", region="us-east-1", model_id="configured-model", session_factory=missing
    )
    assert result["error_category"] == "ProfileNotFound" and not result["inference_invoked"]
    assert "Private diagnostic" not in json.dumps(result)
