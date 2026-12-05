"""Publisher adapters and reproducible, masked held-out sets. No AWS or dataset target URL requests."""

import argparse
import hashlib
import json
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from download_datasets import SOURCES

from app.security.pii_masking import mask_sensitive
from app.security.safe_url import UnsafeURL, parse_safe_url
from app.services.language_service import detect_language
from app.utils.text_cleaner import clean_text


def fingerprint(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def prepare_frame(
    frame,
    *,
    dataset,
    content_column,
    label_column,
    positive_labels,
    negative_labels,
    task,
    input_type="TEXT",
    language="en",
    ignored_labels=frozenset(),
):
    """Never infer/relabel ground truth from the detector's output."""
    import pandas as pd

    positive = {item.casefold() for item in positive_labels}
    negative = {item.casefold() for item in negative_labels}
    if not positive or not negative or positive & negative or (positive | negative) & ignored_labels:
        raise ValueError("Ambiguous publisher label mapping")
    counts = {
        "source_rows": len(frame),
        "missing_rows": 0,
        "excluded_other_task": 0,
        "policy_rejections": 0,
        "duplicates_removed": 0,
        "conflicting_label_rows": 0,
    }
    rows = []
    for index, record in enumerate(
        frame[[content_column, label_column]].itertuples(index=False, name=None), 1
    ):
        content, source_label = record
        if (
            pd.isna(content)
            or pd.isna(source_label)
            or not str(content).strip()
            or not str(source_label).strip()
        ):
            counts["missing_rows"] += 1
            continue
        source_label = str(source_label).strip().casefold()
        if source_label in ignored_labels:
            counts["excluded_other_task"] += 1
            continue
        if source_label not in positive | negative:
            raise ValueError(f"Unmapped publisher label at row {index}")
        content = clean_text(unicodedata.normalize("NFKC", str(content)))
        policy_valid = len(content) <= (2048 if input_type == "URL" else 10000)
        if input_type == "URL":
            try:
                parsed = parse_safe_url(content)
                parts = urlsplit(parsed.original)
                content = urlunsplit(
                    (
                        parts.scheme.lower(),
                        parts.netloc.lower(),
                        parts.path or "/",
                        parts.query,
                        parts.fragment,
                    )
                )
            except UnsafeURL:
                policy_valid = False
        sanitized = mask_sensitive(content).text
        content_hash = fingerprint(sanitized.casefold().strip())
        if not policy_valid or len(sanitized) > 14000 or not sanitized:
            policy_valid = False
            counts["policy_rejections"] += 1
            sanitized = "[INPUT_OUTSIDE_APPLICATION_POLICY]"
        rows.append(
            {
                "id": f"{dataset}:{index}",
                "content": sanitized,
                "content_hash": content_hash,
                "label": int(source_label in positive),
                "source_label": source_label,
                "dataset": dataset,
                "task": task,
                "language": language,
                "detected_language": detect_language(sanitized),
                "input_type": input_type,
                "input_valid": policy_valid,
                "scam_category": "unspecified",
            }
        )
    prepared = pd.DataFrame(rows)
    if prepared.empty:
        raise ValueError("No eligible labelled records")
    conflicts = prepared.groupby("content_hash")["label"].nunique()
    conflicting = prepared["content_hash"].isin(conflicts[conflicts > 1].index)
    counts["conflicting_label_rows"] = int(conflicting.sum())
    prepared = prepared.loc[~conflicting]
    before = len(prepared)
    prepared = prepared.drop_duplicates("content_hash", keep="first")
    counts["duplicates_removed"] = before - len(prepared)
    counts["eligible_unique_rows"] = len(prepared)
    return prepared, counts


def sample_proportionally(frame, maximum, seed):
    if len(frame) <= maximum:
        return frame.sort_values("content_hash")
    counts = frame["label"].value_counts().sort_index()
    allocations = {label: int(count * maximum / len(frame)) for label, count in counts.items()}
    while sum(allocations.values()) < maximum:
        label = max(counts.index, key=lambda item: counts[item] * maximum / len(frame) - allocations[item])
        allocations[label] += 1
    chosen = []
    for label, count in allocations.items():
        part = frame[frame["label"] == label].copy()
        part["sample_hash"] = part["content_hash"].map(lambda value: fingerprint(f"sample:{seed}:{value}"))
        chosen.append(part.sort_values("sample_hash").head(count).drop(columns="sample_hash"))
    import pandas as pd

    return pd.concat(chosen).sort_values("content_hash")


def held_out_split(frame, *, seed, maximum):
    # Identical sanitized content always belongs to the same partition, even across datasets.
    holdout = frame["content_hash"].map(
        lambda value: int(fingerprint(f"split:{seed}:{value}")[:8], 16) % 5 == 0
    )
    return sample_proportionally(frame.loc[~holdout], maximum, seed), sample_proportionally(
        frame.loc[holdout], maximum, seed
    )


def prepare_publisher(name, raw_dir, output, *, seed=20261205, maximum=5000):
    import pandas as pd

    raw_dir, output = Path(raw_dir), Path(output)
    source = SOURCES[name]
    raw = raw_dir / source["filename"]
    provenance = json.loads((raw_dir / (name + ".provenance.json")).read_text(encoding="utf-8"))
    if hashlib.sha256(raw.read_bytes()).hexdigest() != provenance["data_sha256"]:
        raise ValueError("Publisher data checksum differs from provenance")
    if name == "uci_sms":
        frame = pd.read_csv(
            raw, sep="\t", header=None, names=["label", "text"], dtype=str, keep_default_na=False, quoting=3
        )
        options = dict(
            content_column="text",
            label_column="label",
            positive_labels={"spam"},
            negative_labels={"ham"},
            task="spam_proxy",
        )
    elif name == "phiusiil":
        frame = pd.read_csv(raw, usecols=["URL", "label"], dtype=str, keep_default_na=False)
        options = dict(
            content_column="URL",
            label_column="label",
            positive_labels={"0"},
            negative_labels={"1"},
            task="url_phishing",
            input_type="URL",
        )
    elif name == "kannada_synthetic":
        frame = pd.read_csv(raw, dtype=str, keep_default_na=False)
        frame = frame.loc[frame["language"].str.casefold() == "kannada"]
        options = dict(
            content_column="text",
            label_column="label",
            positive_labels={"scam"},
            negative_labels={"ham"},
            task="synthetic_scam_diagnostic",
            language="kn",
        )
    elif name == "mendeley":
        frame = pd.read_csv(raw, dtype=str, keep_default_na=False)
        frame.columns = frame.columns.str.strip().str.casefold()
        options = dict(
            content_column="text",
            label_column="label",
            positive_labels={"smishing"},
            negative_labels={"ham"},
            ignored_labels={"spam"},
            task="sms_smishing",
        )
    else:
        raise ValueError("Unsupported publisher")
    prepared, counts = prepare_frame(frame, dataset=name, **options)
    development, holdout = held_out_split(prepared, seed=seed, maximum=maximum)
    output.mkdir(parents=True, exist_ok=True)
    artifacts = {}
    for partition, part in (("development", development), ("evaluation", holdout)):
        path = output / f"{name}.{partition}.jsonl"
        with path.open("x", encoding="utf-8") as target:
            for record in part.to_dict(orient="records"):
                target.write(json.dumps(record, ensure_ascii=False) + "\n")
        artifacts[partition] = {
            "file": path.name,
            "rows": len(part),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "label_counts": {str(key): int(value) for key, value in part["label"].value_counts().items()},
        }
    manifest = {
        "dataset": name,
        "task": options["task"],
        "source": provenance,
        "preprocessing": counts,
        "seed": seed,
        "max_rows_per_partition": maximum,
        "split": "content-hash groups: 20% holdout / 80% development",
        "sampling": "deterministic proportional class allocation; no detector outcomes consulted",
        "category_labels": "unspecified: publisher does not provide compatible scam categories",
        "policy_rejections": "retained as UNKNOWN predictions, never silently omitted",
        "artifacts": artifacts,
    }
    (output / f"{name}.manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", action="append", choices=list(SOURCES), required=True)
    parser.add_argument("--raw-dir", type=Path, default=Path("datasets/raw/downloads"))
    parser.add_argument("--output", type=Path, default=Path("datasets/evaluation/generated"))
    parser.add_argument("--seed", type=int, default=20261205)
    parser.add_argument("--max-rows", type=int, default=5000)
    args = parser.parse_args(argv)
    if not 10 <= args.max_rows <= 10000:
        parser.error("Choose 10–10000 local samples per partition")
    for name in args.dataset:
        result = prepare_publisher(name, args.raw_dir, args.output, seed=args.seed, maximum=args.max_rows)
        print(
            json.dumps({"dataset": name, "counts": result["preprocessing"], "artifacts": result["artifacts"]})
        )


if __name__ == "__main__":
    main()
