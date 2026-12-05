"""Explicit CSV/TSV label mapping and masking; does not download or train on datasets."""

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.security.pii_masking import mask_sensitive


def records(
    path,
    *,
    text_column,
    label_column,
    positive_labels,
    negative_labels,
    delimiter=",",
    header=True,
    input_type="TEXT",
    language="en",
):
    positive = {value.strip().casefold() for value in positive_labels}
    negative = {value.strip().casefold() for value in negative_labels}
    if not positive or not negative or positive & negative:
        raise ValueError("Supply distinct, nonempty positive and negative label mappings")
    if input_type not in {"TEXT", "URL", "SCREENSHOT"} or language not in {"en", "kn"}:
        raise ValueError("Unsupported input type or explanation language")
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = (
            csv.DictReader(source, delimiter=delimiter) if header else csv.reader(source, delimiter=delimiter)
        )
        for index, row in enumerate(reader, 1):
            try:
                label = row[label_column if header else int(label_column)].strip().casefold()
                text = row[text_column if header else int(text_column)].strip()
            except (KeyError, IndexError, TypeError, ValueError):
                raise ValueError(f"Invalid column layout at row {index}") from None
            if label not in positive | negative:
                raise ValueError(f"Unmapped label at row {index}; specify the dataset's label semantics")
            if not text or len(text) > 10000:
                raise ValueError(f"Empty or oversized content at row {index}")
            yield {
                "id": str(index),
                "content": mask_sensitive(text).text,
                "label": int(label in positive),
                "input_type": input_type,
                "language": language,
            }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--text-column", required=True)
    parser.add_argument("--label-column", required=True)
    parser.add_argument("--positive-label", action="append", required=True)
    parser.add_argument("--negative-label", action="append", required=True)
    parser.add_argument("--delimiter", choices=["csv", "tsv"], default="csv")
    parser.add_argument("--no-header", action="store_true")
    parser.add_argument("--input-type", choices=["TEXT", "URL", "SCREENSHOT"], default="TEXT")
    parser.add_argument("--language", choices=["en", "kn"], default="en")
    args = parser.parse_args(argv)
    if args.input.resolve() == args.output.resolve():
        parser.error("Input and output must be different files")
    # Validate all rows before creating output, so a malformed dataset cannot leave partial output.
    try:
        prepared = list(
            records(
                args.input,
                text_column=args.text_column,
                label_column=args.label_column,
                positive_labels=args.positive_label,
                negative_labels=args.negative_label,
                delimiter="\t" if args.delimiter == "tsv" else ",",
                header=not args.no_header,
                input_type=args.input_type,
                language=args.language,
            )
        )
    except ValueError as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as target:
        for row in prepared:
            target.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"processed_rows": len(prepared), "masking": "best_effort"}))


if __name__ == "__main__":
    main()
