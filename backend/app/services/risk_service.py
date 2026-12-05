import json

from app.services.phishing_service import RULES_DIR

CONFIG = json.loads((RULES_DIR / "risk_weights.json").read_text(encoding="utf-8"))


def assess_risk(
    findings: list[dict], urls: list, content: str, *, incomplete=False
) -> tuple[str, int | None]:
    # A signal contributes at most once, including repeated/overlapping AI and rule findings.
    ids = {item["id"] for item in findings}
    score = sum(CONFIG["weights"].get(rule_id, 0) for rule_id in ids)
    unique_urls = {url.domain: url for url in urls}
    score += sum(
        min(len(set(url.indicators)), 3) * CONFIG["weights"]["url_indicator"] for url in unique_urls.values()
    )
    if any(url.reputation_status == "FLAGGED" for url in urls):
        score += CONFIG["weights"]["reputation_flagged"]
    if score == 0:
        if incomplete:
            return "UNKNOWN", None
        if len(content) >= 60 and len(content.split()) >= 10:
            return "LOW", 0
        return "UNKNOWN", None
    score = min(100, score)
    if score >= CONFIG["thresholds"]["high"]:
        return "HIGH", score
    if score >= CONFIG["thresholds"]["medium"]:
        return "MEDIUM", score
    return "LOW", score


def merge_findings(rule_findings, model_findings):
    merged = list(rule_findings)
    seen = {item["id"] for item in merged}
    for finding in model_findings:
        if finding.rule_id not in seen:
            seen.add(finding.rule_id)
            merged.append({"id": finding.rule_id, "category": "general", "evidence": finding})
    return merged
