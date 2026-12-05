"""Actual offline baselines and explicitly opted-in bounded AI/hybrid comparisons."""

import argparse
import asyncio
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from calculate_metrics import calculate_metrics, plot_confusion
from evaluate_model import evaluate, url_observations

from app.agents.scam_agent import AIUnavailable, AnalysisInput, ScamDetectionAgent
from app.config.settings import Settings
from app.security.pii_masking import mask_sensitive
from app.services.phishing_service import find_indicators
from app.services.risk_service import assess_risk, merge_findings


def source_fingerprint():
    backend = Path(__file__).resolve().parents[1] / "backend/app"
    digest = hashlib.sha256()
    for path in sorted(backend.rglob("*")):
        if path.is_file() and path.suffix in {".py", ".json"}:
            digest.update(str(path.relative_to(backend)).replace("\\", "/").encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def validate_live_plan(*, allow_live, maximum, budget_usd, input_rate, output_rate, settings):
    if not allow_live:
        raise ValueError("Live evaluation requires --allow-live-aws and explicit budget/rates")
    if not 1 <= maximum <= 10 or not 0 < budget_usd <= 100:
        raise ValueError("Choose 1–10 cloud scans and a positive explicit budget <=100 USD")
    if input_rate <= 0 or output_rate <= 0:
        raise ValueError("Supply verified current input/output USD per million tokens")
    if not settings.enable_bedrock or not settings.aws_region or not settings.bedrock_model_id:
        raise ValueError("Bedrock must already be explicitly configured and enabled")
    # Deliberately conservative reserve, not an AWS billing guarantee. SDK calls remain bounded.
    per_scan = ((1_000_000 * input_rate) + (settings.ai_max_tokens * output_rate)) / 1_000_000
    per_scan *= settings.external_api_retries + 1
    if per_scan * maximum > budget_usd:
        raise ValueError("Conservative estimated reserve exceeds the approved budget; reduce scans")
    return {
        "max_live_scans": maximum,
        "reserved_estimate_usd": per_scan * maximum,
        "max_transport_attempts": maximum * settings.ai_max_steps * (settings.external_api_retries + 1),
        "rate_assumption_input_per_million": input_rate,
        "rate_assumption_output_per_million": output_rate,
        "budget_is_not_provider_cutoff": True,
    }


async def compare_live(rows, settings, *, maximum, positive_risks):
    # No deterministic tools/observations in the AI-only ablation. Production tools remain unchanged.
    controller = ScamDetectionAgent(settings, tool_names=frozenset())
    results = {"AI_FINDINGS_ONLY": [], "HYBRID_SHARED_INFERENCE": []}
    try:
        for row in rows[:maximum]:
            if mask_sensitive(row["content"]).text != row["content"]:
                raise ValueError("Dataset needs masking/review before external processing")
            started = time.perf_counter()
            model_findings, status, usage, cloud = [], "UNAVAILABLE", {}, False
            try:
                if not row.get("input_valid", True):
                    raise AIUnavailable("Input outside policy", category="input_policy")
                request = AnalysisInput(
                    sanitized_content=row["content"],
                    input_type=row["input_type"],
                    language=row["language"],
                    rule_findings=[],
                    url_reputation=[],
                    cloud_consent=True,
                    max_tokens=settings.ai_max_tokens,
                    max_steps=settings.ai_max_steps,
                    max_tool_calls=settings.ai_max_tool_calls,
                )
                response = await controller.analyse(request)
                if not response.cloud_processing_used:
                    raise AIUnavailable("Transport was not live", category="not_live")
                model_findings, status = response.findings, "COMPLETED"
                usage, cloud = response.token_usage, response.cloud_processing_used
            except AIUnavailable as error:
                cloud = error.cloud_processing_used
            elapsed = (time.perf_counter() - started) * 1000
            for mode in results:
                risk = "UNKNOWN"
                if status == "COMPLETED":
                    rules = (
                        find_indicators(row["content"], row["language"]) if mode.startswith("HYBRID") else []
                    )
                    observations = url_observations(row) if mode.startswith("HYBRID") else []
                    risk = assess_risk(merge_findings(rules, model_findings), observations, row["content"])[0]
                results[mode].append(
                    {
                        "id": row["id"],
                        "label": row["label"],
                        "risk_level": risk,
                        "prediction": None if risk == "UNKNOWN" else int(risk in positive_risks),
                        "latency_ms": elapsed,
                        "analysis_mode": mode,
                        "ai_status": status,
                        "cloud_processing_used": cloud,
                        "token_usage": usage,
                        "language": row["language"],
                        "dataset": row["dataset"],
                        "task": row["task"],
                    }
                )
    finally:
        controller.close()
    return results


def write_results(output, dataset, mode, predictions):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    stem = dataset + "." + mode.lower()
    with (output / (stem + ".predictions.jsonl")).open("x", encoding="utf-8") as target:
        for record in predictions:
            target.write(json.dumps(record, ensure_ascii=True) + "\n")
    metrics = calculate_metrics(predictions)
    (output / (stem + ".metrics.json")).write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    plot_confusion(metrics, output / (stem + ".confusion.png"), dataset + " / " + mode)
    return metrics


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, default=Path("datasets/evaluation/generated"))
    parser.add_argument("--dataset", action="append", required=True)
    parser.add_argument("--output", type=Path, default=Path("evaluation/results/local-baseline"))
    parser.add_argument("--compare-live", action="store_true")
    parser.add_argument("--allow-live-aws", action="store_true")
    parser.add_argument("--max-live-scans", type=int, default=0)
    parser.add_argument("--budget-usd", type=float, default=0)
    parser.add_argument("--input-usd-per-million", type=float, default=0)
    parser.add_argument("--output-usd-per-million", type=float, default=0)
    args = parser.parse_args(argv)
    # Validate all plans/holdouts before evaluating or issuing any live request.
    live_plan, settings = None, None
    if args.compare_live:
        settings = Settings()
        try:
            live_plan = validate_live_plan(
                allow_live=args.allow_live_aws,
                maximum=args.max_live_scans,
                budget_usd=args.budget_usd,
                input_rate=args.input_usd_per_million,
                output_rate=args.output_usd_per_million,
                settings=settings,
            )
        except ValueError as error:
            parser.error(str(error))
    all_rows, manifests = {}, {}
    for name in args.dataset:
        if not name.replace("_", "").isalnum():
            parser.error("Dataset names must be plain identifiers")
        manifest = json.loads((args.prepared / (name + ".manifest.json")).read_text(encoding="utf-8"))
        path = args.prepared / manifest["artifacts"]["evaluation"]["file"]
        if path.parent.resolve() != args.prepared.resolve():
            parser.error("Holdout must stay within the prepared directory")
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["artifacts"]["evaluation"]["sha256"]:
            parser.error("Frozen holdout checksum changed")
        all_rows[name] = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        manifests[name] = manifest
    if args.compare_live and sum(len(rows) for rows in all_rows.values()) > args.max_live_scans:
        # A bounded subset is chosen before outcomes, never thousands of records silently.
        slots = args.max_live_scans // len(all_rows)
        if slots < 1:
            parser.error("The scan limit must cover at least one example per selected dataset")
        all_rows = {
            name: sorted(rows, key=lambda item: item["content_hash"])[:slots]
            for name, rows in all_rows.items()
        }
    if args.output.exists():
        parser.error("Use a fresh output directory to preserve benchmark history")
    summary = {
        "engine_source_sha256": source_fingerprint(),
        "positive_risks": ["MEDIUM", "HIGH"],
        "negative_risks": ["LOW"],
        "abstention": "UNKNOWN",
        "live_plan": live_plan,
        "live_evaluation_status": "requested"
        if args.compare_live
        else "NOT_RUN: no authorized live evaluation",
        "comparison_definition": "AI-only has no rule tools or rule prompt findings. Hybrid adds local rule signals to the same validated AI findings, without extra model requests; this is a scoring ablation, not a separately prompted production-agent benchmark.",
        "datasets": {},
    }
    for name, rows in all_rows.items():
        predictions = list(evaluate(rows))
        metrics = {"RULE_BASED": write_results(args.output, name, "RULE_BASED", predictions)}
        if args.compare_live:
            comparisons = asyncio.run(
                compare_live(rows, settings, maximum=len(rows), positive_risks={"MEDIUM", "HIGH"})
            )
            for mode, records in comparisons.items():
                metrics[mode] = write_results(args.output, name, mode, records)
        summary["datasets"][name] = {"manifest": manifests[name], "engines": metrics}
        print(json.dumps({"dataset": name, "samples": len(rows), "metrics": metrics}))
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    with (args.output / "summary.csv").open("x", encoding="utf-8", newline="") as target:
        columns = [
            "dataset",
            "engine",
            "samples",
            "accuracy",
            "precision",
            "recall",
            "f1",
            "coverage",
            "abstentions",
            "false_positive_rate",
            "false_negative_rate_including_abstentions",
            "mean_latency_ms",
            "median_latency_ms",
            "p95_latency_ms",
        ]
        writer = csv.DictWriter(target, fieldnames=columns)
        writer.writeheader()
        for name, data in summary["datasets"].items():
            for mode, metrics in data["engines"].items():
                writer.writerow(
                    {"dataset": name, "engine": mode, **{key: metrics.get(key) for key in columns[2:]}}
                )


if __name__ == "__main__":
    main()
