"""Offline dataset runner using production rules. An injected predictor can support future AI benchmarks."""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.security.pii_masking import mask_sensitive
from app.security.safe_url import UnsafeURL
from app.services.phishing_service import find_indicators
from app.services.risk_service import assess_risk
from app.services.url_service import analyse_url
from app.utils.text_cleaner import clean_text
from app.utils.url_parser import extract_urls


def url_observations(row):
    text = mask_sensitive(clean_text(row["content"])).text
    urls = []
    for url in [text] if row["input_type"] == "URL" else extract_urls(text, 5):
        try:
            urls.append(analyse_url(url, row["language"]))
        except UnsafeURL:
            continue
    return urls


def rule_predict(row):
    if row.get("input_valid") is False:
        return "UNKNOWN"
    text = mask_sensitive(clean_text(row["content"])).text
    if row["input_type"] == "URL":
        try:
            analyse_url(text, row["language"])
        except UnsafeURL:
            return "UNKNOWN"
    urls = url_observations(row)
    return assess_risk(find_indicators(text, row["language"]), urls, text)[0]


def evaluate(
    rows, predictor=rule_predict, *, positive_risks=frozenset({"MEDIUM", "HIGH"}), mode="RULE_BASED"
):
    if not positive_risks or not positive_risks <= {"LOW", "MEDIUM", "HIGH"}:
        raise ValueError("Explicitly choose one or more known risk levels as positive")
    for row in rows:
        if type(row.get("label")) is not int or row["label"] not in {0, 1}:
            raise ValueError("Dataset requires explicit binary label mapping")
        if row.get("input_type") not in {"TEXT", "URL", "SCREENSHOT"} or row.get("language") not in {
            "en",
            "kn",
        }:
            raise ValueError("Invalid input type or language")
        if not isinstance(row.get("content"), str) or not 0 < len(row["content"]) <= 14000:
            raise ValueError("Invalid dataset content")
        started = time.perf_counter()
        risk = predictor(row)
        elapsed = (time.perf_counter() - started) * 1000
        if risk not in {"LOW", "MEDIUM", "HIGH", "UNKNOWN"}:
            raise ValueError("Predictor returned an invalid risk level")
        # Prediction artifacts deliberately omit content, evidence, prompts, and user identifiers.
        yield {
            "id": row["id"],
            "label": row["label"],
            "risk_level": risk,
            "prediction": None if risk == "UNKNOWN" else int(risk in positive_risks),
            "latency_ms": elapsed,
            "analysis_mode": mode,
            "dataset": row.get("dataset", "unspecified"),
            "task": row.get("task", "unspecified"),
            "language": row["language"],
            "content_hash": row.get("content_hash"),
        }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--positive-risk", action="append", choices=["LOW", "MEDIUM", "HIGH"], required=True)
    args = parser.parse_args(argv)
    if args.dataset.resolve() == args.output.resolve():
        parser.error("Input and output must be different files")
    with args.dataset.open(encoding="utf-8") as source:
        rows = [json.loads(line) for line in source if line.strip()]
    predictions = list(evaluate(rows, positive_risks=frozenset(args.positive_risk)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as target:
        for result in predictions:
            target.write(json.dumps(result) + "\n")
    print(json.dumps({"evaluated_samples": len(predictions), "analysis_mode": "RULE_BASED"}))


if __name__ == "__main__":
    main()
