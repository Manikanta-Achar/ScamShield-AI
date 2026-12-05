# Licensed dataset preparation and evaluation

The project now contains working acquisition/preprocessing/evaluation code and actual aggregate results. Raw and masked message artifacts stay in ignored folders. Empty CSV placeholders were removed so they cannot be mistaken for downloaded datasets.

## Sources and labels

| Adapter | Source/license | Target mapping |
| --- | --- | --- |
| `mendeley` | [Mishra/Soni SMS Phishing v1](https://data.mendeley.com/datasets/f45bkkt8pr/1), CC BY 4.0 | `smishing`=1, `ham`=0; `spam` excluded as another task |
| `uci_sms` | [UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection), CC BY 4.0 | `spam`=1, `ham`=0; spam proxy, not fraud labels |
| `phiusiil` | [UCI PhiUSIIL](https://archive.ics.uci.edu/dataset/967/phiusil+phishing+url+dataset), CC BY 4.0 | Original `0` phishing ->1; original `1` legitimate ->0 |
| `kannada_synthetic` | [Indian Multilingual Scam & Ham SMS](https://huggingface.co/datasets/anmolshrivastav/scam_ham_india_14_languages), card declares MIT and synthetic generation | Kannada subset only; `scam`=1, `ham`=0 |

The Mendeley archive SHA-256 is verified against publisher metadata. All downloads record SHA-256, source URL, citation, license and size. Kannada uses immutable publisher revision `34e2c413aefd2e8f2a6e93177a155f29733290a5`. No publisher Python code is executed and no suspicious URLs inside dataset records are fetched. Files are downloaded only from fixed approved publisher/CDN hosts with size/redirect/archive limits. Access restrictions are not bypassed.

## Reproduce locally

From the repository root:

```powershell
.\backend\venv\Scripts\python.exe -m pip install -r backend/requirements-evaluation.txt
.\backend\venv\Scripts\python.exe evaluation/download_datasets.py --dataset mendeley --dataset uci_sms --dataset phiusiil --dataset kannada_synthetic
.\backend\venv\Scripts\python.exe evaluation/prepare_benchmarks.py --dataset mendeley --dataset uci_sms --dataset phiusiil --dataset kannada_synthetic
.\backend\venv\Scripts\python.exe evaluation/run_benchmarks.py --dataset mendeley --dataset uci_sms --dataset phiusiil --dataset kannada_synthetic
```

Existing outputs are not overwritten; select fresh `--output` directories or reuse the already verified artifacts. Raw downloads/provenance live in `datasets/raw/downloads/`, frozen masked partitions in `datasets/evaluation/generated/`, and prediction/metric/plot runs in `evaluation/results/`. All are ignored. [Published aggregate results](../docs/model_performance_report.md) contain no raw messages.

Preprocessing handles missing mandatory values, normalization, explicit labels, source tracking, language subsets, sensitive-value masking, URL normalization and duplicate/conflicting-label groups. Scam categories are `unspecified` when not supplied by a publisher; detector predictions are never reused as gold categories. Invalid/oversized policy inputs remain represented as UNKNOWN. URL normalization never visits a target.

The seed `20261205` and sanitized-content hashes define disjoint development/held-out groups. Class-proportional sampling caps each group at 5,000 rows. Duplicate messages across sources receive the same partition. No detector outcomes influence sampling. Publisher tasks remain separate; no combined headline accuracy is reported. Public synthetic Kannada does not establish independently reviewed natural-language performance.

Primary accuracy includes UNKNOWN as incorrect. Recall/F1 include positive abstentions as misses; confusion matrices expose a third UNKNOWN column. Decided-only scores remain secondary. CSV/JSON results include precision, recall, F1, false positives, decided false negatives, positive abstentions, false-positive/miss rates, coverage and mean/median/p95 timing. Current rule results are poor; 95% is an unmet goal.

## Other datasets and future live comparison

The generic CSV/TSV adapter remains available:

```powershell
.\backend\venv\Scripts\python.exe evaluation/preprocess_dataset.py path/to/reviewed.csv datasets/processed/reviewed.jsonl --text-column message --label-column label --positive-label scam --negative-label genuine --language en
.\backend\venv\Scripts\python.exe evaluation/evaluate_model.py datasets/processed/reviewed.jsonl evaluation/results/rules.jsonl --positive-risk MEDIUM --positive-risk HIGH
.\backend\venv\Scripts\python.exe evaluation/calculate_metrics.py evaluation/results/rules.jsonl
```

For headerless TSV use `--delimiter tsv --no-header` and numeric column indices. Verify license and label meanings before use. Automated masking is best-effort; manually review material before sharing it.

`run_benchmarks.py --compare-live` requires all of `--allow-live-aws`, `--max-live-scans` (1–10 total), an explicit `--budget-usd`, verified current input/output rates per million tokens, and an already enabled/configured Bedrock environment. It refuses missing/over-budget plans before AWS client construction. It validates frozen holdout checksums and sends only sanitized content. AI-only removes rule tools/prompt findings; hybrid adds local rules/URL patterns to the same validated AI findings without extra requests. This comparison is a scoring ablation, not a separately prompted production-agent benchmark. Failures remain UNAVAILABLE/UNKNOWN rather than fake AI results.

No live evaluation was authorized or run in this session. Provider billing cannot be guaranteed by an application estimate or AWS Budgets alerts. Do not run large public datasets through AWS without a separate reviewed cost/data plan. Use development data for improvements and reserve fresh untouched material for later independent measurement; no foundation model is trained here.
