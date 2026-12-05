# Measured local baseline performance

Measured on 5 December 2026 with Python 3.14.5. These are actual deterministic-rule evaluations. No Bedrock inference, model training, live VirusTotal lookup, or suspicious-site request was performed. Live AI/hybrid evaluation is **not run**: AWS credentials are absent and the operator selected read-only AWS checks.

The 95% accuracy target is **not met**. Current rules have low recall and limited URL coverage. This prototype needs further development and independently evaluated live AI before supporting real-world safety decisions. High conditional precision here often comes from only one positive prediction and must not be presented as comprehensive detection.

## Sources actually obtained

| Source | Downloaded records | License and target |
| --- | ---: | --- |
| [Mendeley SMS Phishing v1](https://data.mendeley.com/datasets/f45bkkt8pr/1), Mishra and Soni, DOI 10.17632/f45bkkt8pr.1 | 5,971 | CC BY 4.0; `smishing` positive, `ham` negative; 489 `spam` rows excluded from this distinct phishing task |
| [UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection), Almeida and Hidalgo, DOI 10.24432/C5CC84 | 5,574 in the downloaded file | CC BY 4.0; `spam` positive / `ham` negative; a spam-proxy task, not financial-fraud accuracy |
| [PhiUSIIL](https://archive.ics.uci.edu/dataset/967/phiusil+phishing+url+dataset), Prasad and Chandra, DOI 10.1016/j.cose.2023.103545 | 235,795 | CC BY 4.0; publisher `0` phishing maps to positive, `1` legitimate maps to negative |
| [Indian Multilingual Scam & Ham SMS](https://huggingface.co/datasets/anmolshrivastav/scam_ham_india_14_languages), anmolshrivastav | 14,000 across languages; 1,000 Kannada rows used | Publisher dataset card declares MIT and **synthetic** generation; `scam` positive / `ham` negative |

The Mendeley archive was checked against its publisher SHA-256. Every downloaded archive/data file has a local SHA-256 provenance record. The Kannada publisher revision is pinned to `34e2c413aefd2e8f2a6e93177a155f29733290a5`. Source/license URLs, citations, checksums, preprocessing counts and frozen holdout hashes are included in [evaluation_results.json](evaluation_results.json). Raw/processed messages remain ignored local artifacts; only aggregate results and plots are published in this repository.

No natural Kannada phishing corpus with independently verified labels was established during this run. The public synthetic Kannada result is a diagnostic and does not establish real-world Kannada accuracy or human review. No authored synthetic examples are misrepresented as downloaded records.

## Protocol

Normalization preserves publisher labels and task boundaries. Text is normalized, masked and deduplicated using a sanitized-content hash. All rows in a conflicting-label duplicate group are excluded and counted; the detector never chooses a favorable label. Missing mandatory values are counted and omitted. Out-of-policy inputs remain represented and abstain. Only URL/label fields are used from PhiUSIIL; webpage-derived columns are not supplied to the detector and no website is visited.

The split seed is `20261205`. A content-hash partition assigns approximately 20% to evaluation and 80% to development, with identical sanitized content assigned consistently across sources. Proportional class sampling caps each partition at 5,000 records. The holdouts were prepared and hashed before measuring outcomes. No prompts, weights or rules were tuned on these evaluation examples. Later non-scoring fixes were followed by a final rerun on the same frozen inputs; prediction counts stayed unchanged. All fingerprints and limits are recorded with the results.

`MEDIUM` and `HIGH` are positive predictions, `LOW` is negative, and `UNKNOWN` abstains. Primary accuracy counts every abstention as incorrect. Recall/F1 count positive abstentions as misses. Confusion matrices retain an explicit UNKNOWN column. Decided-only metrics are secondary and never replace the full denominator. Rates describe agreement with these dataset labels, not calibrated fraud probability.

## Actual results

| Dataset/task | Holdout N | Primary accuracy | Precision | Recall | F1 | Coverage | UNKNOWN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mendeley smishing | 1,096 | 39.69% | 100.00% | 0.98% | 1.94% | 48.36% | 566 |
| UCI spam proxy | 1,031 | 38.89% | 0.00% | 0.00% | 0.00% | 50.15% | 514 |
| PhiUSIIL URL phishing | 5,000 | 0.82% | 100.00% | 0.05% | 0.10% | 3.30% | 4,835 |
| Kannada synthetic scam diagnostic | 201 | 53.73% | 100.00% | 11.43% | 20.51% | 100.00% | 0 |

| Dataset | TP | TN | FP | Decided FN | Abstained positive | False-positive rate | Miss rate including positive abstentions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mendeley | 1 | 434 | 0 | 95 | 6 | 0.00% | 99.02% |
| UCI | 0 | 401 | 0 | 116 | 7 | 0.00% | 100.00% |
| PhiUSIIL | 1 | 40 | 0 | 124 | 1,943 | 0.00% | 99.95% |
| Kannada synthetic | 12 | 96 | 0 | 93 | 0 | 0.00% | 88.57% |

| Dataset | Mean ms | Median ms | p95 ms |
| --- | ---: | ---: | ---: |
| Mendeley | 0.392 | 0.278 | 0.735 |
| UCI | 0.319 | 0.265 | 0.585 |
| PhiUSIIL | 0.769 | 0.634 | 1.394 |
| Kannada synthetic | 0.756 | 0.601 | 0.950 |

Timing is local predictor elapsed time only; it excludes browser OCR, HTTP, authentication, database operations and cloud latency. p95 uses nearest rank. Zero-positive precision/recall/F1 use the documented zero convention. Class imbalance, old SMS samples, conservative UNKNOWN decisions and missing webpage/reputation content limit interpretation. The datasets measure different tasks and are not combined into one headline accuracy.

[Machine-readable CSV](evaluation_results.csv) and [complete JSON](evaluation_results.json) contain exact values and secondary metrics.

![Mendeley confusion matrix with UNKNOWN retained](evaluation_figures/mendeley.rule_based.confusion.png)

![UCI spam proxy confusion matrix](evaluation_figures/uci_sms.rule_based.confusion.png)

![PhiUSIIL URL-only confusion matrix](evaluation_figures/phiusiil.rule_based.confusion.png)

![Public synthetic Kannada confusion matrix](evaluation_figures/kannada_synthetic.rule_based.confusion.png)

## Reproduction and next evaluation

From the repository root, use the existing environment:

```powershell
.\backend\venv\Scripts\python.exe -m pip install -r backend/requirements-evaluation.txt
.\backend\venv\Scripts\python.exe evaluation/download_datasets.py --dataset mendeley --dataset uci_sms --dataset phiusiil --dataset kannada_synthetic
.\backend\venv\Scripts\python.exe evaluation/prepare_benchmarks.py --dataset mendeley --dataset uci_sms --dataset phiusiil --dataset kannada_synthetic
.\backend\venv\Scripts\python.exe evaluation/run_benchmarks.py --dataset mendeley --dataset uci_sms --dataset phiusiil --dataset kannada_synthetic --output evaluation/results/reproduction
```

Outputs are exclusive: use fresh directories or reuse verified downloads/prepared files; scripts do not overwrite existing runs. The generic CSV/TSV adapter remains available for other reviewed datasets.

The future comparison command requires `--compare-live`, `--allow-live-aws`, a maximum of 1–10 scans, an explicit USD budget and operator-supplied current token rates. It validates a conservative reserve before any client is constructed. AI-only disables deterministic tools and rule prompt findings. Hybrid combines the same validated AI findings with local phishing/URL rules without extra model calls; this is a scoring ablation, not a separately prompted production-agent benchmark. Failed AI stays unavailable/UNKNOWN in its metrics. A small sample cannot establish broad model accuracy. No comparison command was executed in this read-only session.

Future improvements should use development data, reviewed natural Kannada material, appropriate ground truth and a fresh untouched test set. Reassess model access, privacy, billing and current [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) before any live sample. AWS budget alerts are notifications, not a guaranteed spending cutoff.
