"""Independent evaluation metrics: UNKNOWN remains in the primary denominator."""

import argparse
import json
import math
import statistics
from pathlib import Path


def calculate_metrics(rows):
    from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

    rows = list(rows)
    actual, predicted, latencies = [], [], []
    for row in rows:
        label, prediction, latency = row["label"], row["prediction"], row["latency_ms"]
        if (
            type(label) is not int
            or label not in {0, 1}
            or (prediction is not None and (type(prediction) is not int or prediction not in {0, 1}))
        ):
            raise ValueError("Labels/predictions must be 0, 1, or an explicitly abstained prediction")
        if (
            isinstance(latency, bool)
            or not isinstance(latency, (int, float))
            or not math.isfinite(latency)
            or latency < 0
        ):
            raise ValueError("Latency must be finite and nonnegative")
        actual.append(label)
        predicted.append(-1 if prediction is None else prediction)
        latencies.append(latency)
    if not rows:
        return {
            "samples": 0,
            "accuracy": None,
            "coverage": 0.0,
            "abstentions": 0,
            "precision": 0.0,
            "recall": 0.0,
            "f1": 0.0,
            "confusion_matrix": [[0, 0, 0], [0, 0, 0]],
        }
    matrix = confusion_matrix(actual, predicted, labels=[0, 1, -1])[:2].tolist()
    (tn, fp, un), (fn, tp, up) = matrix
    precision, recall, f1, _ = precision_recall_fscore_support(actual, predicted, labels=[1], zero_division=0)
    decided = [index for index, value in enumerate(predicted) if value != -1]
    decided_metrics = None
    if decided:
        decided_actual = [actual[index] for index in decided]
        decided_predicted = [predicted[index] for index in decided]
        dp, dr, df, _ = precision_recall_fscore_support(
            decided_actual, decided_predicted, labels=[1], zero_division=0
        )
        decided_metrics = {
            "accuracy": float(accuracy_score(decided_actual, decided_predicted)),
            "precision": float(dp[0]),
            "recall": float(dr[0]),
            "f1": float(df[0]),
        }
    return {
        "samples": len(rows),
        "true_positives": tp,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "abstentions": un + up,
        "abstained_positive": up,
        "abstained_negative": un,
        "coverage": len(decided) / len(rows),
        "accuracy": float(accuracy_score(actual, predicted)),
        "accuracy_counting_abstentions_incorrect": float(accuracy_score(actual, predicted)),
        "precision": float(precision[0]),
        "recall": float(recall[0]),
        "f1": float(f1[0]),
        "false_positive_rate": fp / (tn + fp + un) if tn + fp + un else None,
        "false_negative_rate_including_abstentions": (fn + up) / (tp + fn + up) if tp + fn + up else None,
        "decided_metrics": decided_metrics,
        "confusion_matrix": matrix,
        "matrix_rows": ["negative", "positive"],
        "matrix_columns": ["negative", "positive", "UNKNOWN"],
        "metric_scope": "Primary accuracy includes all records and counts UNKNOWN as incorrect; recall/F1 include positive abstentions as misses. Decided-only metrics are secondary; abstentions remain separate in the confusion matrix.",
        "mean_latency_ms": statistics.fmean(latencies),
        "median_latency_ms": statistics.median(latencies),
        "p95_latency_ms": sorted(latencies)[math.ceil(len(rows) * 0.95) - 1],
    }


def plot_confusion(metrics, output, title):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    matrix = np.array(metrics["confusion_matrix"])
    figure, axes = plt.subplots(figsize=(6.4, 3.8), layout="constrained")
    axes.imshow(matrix, cmap="Blues")
    axes.set(
        xticks=range(3),
        xticklabels=["Negative", "Positive", "UNKNOWN"],
        yticks=range(2),
        yticklabels=["Negative", "Positive"],
        xlabel="Predicted label",
        ylabel="Publisher label",
        title=title,
    )
    for (row, column), value in np.ndenumerate(matrix):
        axes.text(
            column,
            row,
            str(value),
            ha="center",
            va="center",
            color="white" if value > matrix.max() / 2 else "black",
            fontsize=12,
        )
    figure.savefig(output, dpi=180)
    plt.close(figure)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args(argv)
    with args.predictions.open(encoding="utf-8") as source:
        result = calculate_metrics(json.loads(line) for line in source if line.strip())
    if args.plot:
        plot_confusion(result, args.plot, "ScamShield evaluation (abstentions retained)")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
