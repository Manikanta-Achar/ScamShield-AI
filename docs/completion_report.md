# ScamShield AI completion report

Verified on **5 December 2026**. The local application and evaluation work are implemented and tested. Live AWS and hosted deployment remain external release requirements. The operator explicitly selected read-only AWS checks and confirmed that no AWS profile/credentials are available on this machine. No Bedrock inference, public deployment, DNS change or paid infrastructure creation was performed.

## Acceptance status

| Requested item | Actual result |
| --- | --- |
| Completed features | All ten feature paths are implemented: guarded AI integration, phishing/social engineering, safe URLs, local OCR, English/Kannada review, heuristic risk, explainable reports, curated recommendations, actual saved-data dashboard and privacy/security. Live AI verification remains blocked |
| Modified files | [Complete current working-tree inventory](changed_files.txt), including earlier implementation work. Key additions in this pass are evaluation acquisition/preparation/benchmark modules, real aggregate results/figures, ProfileEditor, read-only AWS diagnostics, production containers/proxy/Compose and expanded tests/docs |
| Dependencies | New optional evaluation: Pandas **3.1.2**, scikit-learn **1.9.1**, Matplotlib **3.11.2**. Supporting NumPy **2.5.5**, SciPy **1.18.1**, Pillow **13.0.0**, Joblib **1.6.0**, Cloudpickle **3.1.3**, Contourpy **1.4.0**, Cycler **0.12.1**, Fonttools **4.69.1**, Kiwisolver **1.5.1**, Narwhals **2.30.0**, Threadpoolctl **3.8.0**, tzdata **2026.6**. i18next updated **25.10.10 -> 26.3.4** for the confirmed [prototype-corruption advisory](https://github.com/advisories/GHSA-6jcc-5g8w-32mx) |
| AWS authentication | **Unverified / blocked**. Read-only diagnostic returned `ProfileNotFound` for `scamshield`; AWS CLI and local credential/profile files are absent |
| Live Bedrock | **Not run**, consistent with missing credentials and the explicit read-only instruction |
| Nova 2 Lite | Real SDK/configuration path prepared for `us.amazon.nova-2-lite-v1:0` / `us-east-1`; actual account availability, permissions, quotas and output quality unverified |
| Strands Agents | Official SDK **1.69.0** executes in tests with real Agent/BedrockModel and stubbed/blocked AWS transport. Five restricted tools, isolated scans, structured output and real execution budgets verified |
| Frontend/backend | Real Chrome -> FastAPI -> Atlas flow passed, with no API interception: registration/login, profile edits, save/reload, actual counts, cloud opt-out, URL, real browser OCR, Kannada, history clearing and account deletion |
| User security | Argon2 hashes, JWT HTTP-only cookies, expiry/refresh rotation, CSRF, authenticated ownership, secure errors and content-free logs preserved. Account/password/hash/cookie/token/URI data is explicitly tested absent from Bedrock request bodies |
| Unauthorized access | Tests pass for invalid/expired authentication, cross-user read/delete/save attempts, NoSQL operators and protected endpoints; owner identity comes from the authenticated session |
| Privacy | Local and backend masking, editable preview, cloud consent, no original image uploads, safe domain-only reputation policy, actual cloud-use flags, signed saves and deletion tested. Masking remains best-effort |
| Datasets obtained | Real Mendeley **5,971**, UCI SMS **5,574 in downloaded file**, PhiUSIIL **235,795**, and public synthetic multilingual **14,000**, of which **1,000 Kannada** records were used. Licenses/checksums/mappings recorded |
| Actual metrics | Local-rule holdout accuracy: Mendeley **39.69%**, UCI spam proxy **38.89%**, PhiUSIIL URL-only **0.82%**, public synthetic Kannada **53.73%**, with UNKNOWN counted incorrect. The **95% goal is not met**. Full precision/recall/F1, errors/abstentions, latency and plots are in the [performance report](model_performance_report.md) |
| Automated tests | **158 backend tests passed** against real disposable Atlas databases; AWS/reputation transport mocked, never fabricated as live AI. Seven frontend unit checks, six browser regressions, seven intercepted API browser tests, an expanded real browser flow and a focused real storage-consent/save/reload check passed |
| Frontend build/audits | Production build passed. npm audit: **0 vulnerabilities** after i18next fix. Python `pip check`, OSV advisory audit and Ruff passed. Repository credential scan passed |
| Known limits | Weak measured fallback detection, absent live AI evaluation, synthetic-only Kannada evidence, heuristic masking/language detection, no safety guarantee, in-flight request cancellation limits, Chrome-only browser verification and future recovery/email-verification/MFA |
| Deployment readiness | Source configuration prepared; Compose YAML parsed. Docker/hosted CI/public HTTPS/Cloudflare/IAM runtime testing remains unverified because Docker, deployment accounts and live AWS access are not available |
| Approval/external requirements | A future explicit live-inference cost/data approval plus credentials; hosted environment/domain and deployment authorization; effective IAM/logging/retention review; target container/runtime verification; quality improvement on development data followed by fresh independent evaluation |
| Run commands | Exact backend/frontend commands below; current primary local servers remain available on ports 8000/5173 |

Core versions were preserved: Python **3.14.5**, FastAPI **0.165.1**, Starlette **1.10.0**, OpenTelemetry API/SDK **1.45.3**, Boto3/Botocore **1.44.18**. The incompatible OpenTelemetry 1.46 logger API was not reintroduced. No site-packages source was manually edited. Existing `.env` credentials and feature limits were preserved.

## Concrete fixes in this pass

- Live dashboard totals/charts count saved reports only and include UNKNOWN. Explicit demo behavior is retained.
- Profile name/preferred-language editing uses the real PATCH endpoint and refreshes authenticated UI state.
- Cloud opt-out permits server-local rule scans, with a clear local-processing consent description and no Bedrock/reputation request.
- Saving immediately adopts the canonical backend response, including summary-only content removal and actual privacy flags.
- History clearing uses the bulk API and revokes pending receipts; authenticated users can clear outstanding history even when their current tab has no saved report.
- Specific rate-limit errors are translated. Internship and basic romanized Kannada patterns were added before the benchmark holdouts were measured.
- Production configuration rejects MongoDB TLS/SSL disablement and insecure certificate options. The private readiness probe supplies the origin gate header without logging it or using an environment HTTP proxy.
- Licensed dataset acquisition checks hosts/sizes/checksums, does not execute publisher code and never visits submitted dataset URLs. Pandas preprocessing/scikit-learn metrics now handle frozen splits, duplicates/conflicts, task separation, policy rejections and abstentions honestly.
- Future AI/hybrid evaluation has explicit opt-in, maximum ten scans, a budget/rate plan and no silent fallback labelled as AI. No live comparison was executed.
- Production frontend/backend images, private Nginx proxy, environment template, Compose, Cloudflare plan guide and CI checks are prepared. Empty dataset/guardrail placeholders were removed rather than labelled as implemented data/resources.

## Verification scope and cleanup

The 158-test suite uses actual PyMongo/Atlas transactions and uniquely named disposable databases. Official Strands/Botocore tests stub model transport and forbid live AWS HTTP. Real HTTP root, health, readiness, Swagger and OpenAPI returned 200; unauthenticated access returned 401 and private metadata URLs returned 422. Registration/login/all three scanners, masking, evidence, recommendations and no automatic report storage were verified against the unchanged main server.

The expanded browser flow used an isolated local server with a separate disposable Atlas database and storage enabled, while preserving the operator's actual storage-disabled `.env`. It verified a genuine save/reload, saved-only dashboard counts, local-only scanning, real Tesseract OCR, Kannada, bulk history clearing and account deletion. The temporary server stopped and its database was removed afterward; the primary local servers were retained.

Aggregate evaluation JSON/CSV and four confusion matrices are published under `docs/`. Individual raw/processed/prediction artifacts remain ignored local files. Holdouts were frozen before outcomes; no rule weights or prompts were tuned on those examples. Later fixes did not change the measured prediction counts. The current data do not establish broad multilingual or real-world fraud accuracy.

Follow-up report fixes make unsaved scans visible in Overview for the current tab while keeping statistics based on saved reports. The save confirmation can explicitly enable account storage and save a new report; cancellation changes neither consent nor history. Account preferences synchronize with Privacy center and survive reload. Backend-disabled storage and missing save receipts produce actionable messages. A focused real Chrome/FastAPI/Atlas check verified this path and removed its synthetic account and report. The actual `.env` was preserved; optional backend storage was enabled only for the local running process.

## Exact local commands

From the repository root, backend:

```powershell
.\backend\venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

In another terminal:

```powershell
cd frontend
npm run dev -- --port 5173 --strictPort
```

Open **http://localhost:5173** and **http://localhost:8000/docs**. Do not start duplicate servers on occupied ports. The current AWS-disabled mode reports `RULE_BASED`, not a fabricated Bedrock answer. See [README](../README.md), [deployment gates](deployment.md), [AWS diagnostics/activation](aws_integration.md) and [dataset reproduction](../datasets/README.md) for further commands.
