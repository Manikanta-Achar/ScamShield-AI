# ScamShield AI

**Check Before You Trust.** A privacy-conscious scam review assistant for suspicious messages, URLs and screenshot text, with English and Kannada interfaces.

Scam messages use urgency, impersonation and requests for credentials or payment to pressure people into acting. ScamShield combines browser masking and OCR, controlled AI integration, deterministic security checks, grounded evidence and curated safety guidance. Users review sanitized content before it is submitted and choose whether to save a report.

The local application, Atlas integration and automated tests work. **Live Bedrock is unverified:** this machine has no AWS profile/credentials, and the operator selected read-only AWS checks. The rule engine works without AWS. Actual independent baseline evaluation shows low recall and substantial abstention; **95% accuracy has not been achieved or claimed**. See the [measured performance report](docs/model_performance_report.md) and [completion report](docs/completion_report.md).

## Ten features and status

| Feature | Implemented behavior and verification |
| --- | --- |
| 1. AI scam detection | Real Strands Agent/BedrockModel integration for Nova 2 Lite; official SDK execution tested with stubbed transport. Live authorization/model quality remains blocked |
| 2. Phishing/social engineering | Grounded English/Kannada rules, internship/job/payment/OTP/UPI patterns and validated contextual AI findings; limited real-dataset coverage documented |
| 3. URL analysis | Safe parsing, domain/shortener/IP/Unicode/lookalike checks; no suspicious-site fetches; optional allowlisted VirusTotal domain lookups |
| 4. Screenshot scanning | Browser Tesseract.js, PNG/JPG/WEBP, drag/drop, preview, progress, editable text and confidence; real browser OCR verified |
| 5. Multilingual review | English/Kannada interface and explanations; mixed/romanized language heuristics; exact evidence preserved. Public synthetic Kannada evaluated separately |
| 6. Risk assessment | Backend weights, deduplication, LOW/MEDIUM/HIGH/UNKNOWN, heuristic score with uncertainty; no probability or safety guarantee |
| 7. Explainable reports | Schema-validated evidence, source labels, actual processing mode/privacy, signed save receipts, summary-only default |
| 8. Safety guidance | Curated bilingual banking/UPI/phishing/job/impersonation advice, 1930 and the official cybercrime portal |
| 9. Dashboard | Actual saved reports, all four risk counts, charts, recent history, filters, empty states and quick scans; unsaved scans do not inflate live counts |
| 10. Privacy/security | Local/secondary masking, cloud opt-out with local fallback, Argon2, cookie JWT/rotation, CSRF, ownership checks, rate limits and deletion |

Profile editing, history clearing and account deletion use real backend APIs. The explicitly selected demo remains separate and labelled; it does not impersonate real AI or authentication.

## Stack and architecture

React, Vite, Tailwind CSS, JavaScript, i18next and Recharts power the interface. FastAPI, asynchronous PyMongo/Atlas, JWT and Argon2 power the backend. Optional AI uses Boto3, Bedrock, Amazon Nova 2 Lite and Strands Agents. VirusTotal is domain-only and opt-in. Pandas, scikit-learn and Matplotlib provide separate offline evaluation; Pytest and Playwright cover behavior. Cloudflare deployment is prepared, not provisioned.

```mermaid
flowchart LR
  User[User] --> Browser[React: local OCR and masking]
  Browser --> Review[Editable privacy review and consent]
  Review --> API[FastAPI: cookies, CSRF, validation and rate limits]
  API --> Mask[Secondary masking and safe URL parsing]
  Mask --> Rules[Local security rules]
  Mask -->|Enabled and consented only| Agent[Isolated Strands Agent / Nova 2 Lite]
  Agent --> Tools[Five restricted read-only tools]
  Rules --> Validate[Grounded evidence and backend risk scoring]
  Agent --> Validate
  Validate --> Report[Actual mode, uncertainty and privacy status]
  Report -->|Separate storage consent| Atlas[Owner-scoped Atlas reports]
  API --> Auth[Separate authentication collections]
```

Authentication records, passwords, cookies, JWTs, credentials and profile details never enter the agent prompt. Tools cannot access authentication collections, execute commands, open arbitrary URLs or change databases. Instructions inside submissions remain untrusted data. These controls reduce prompt-injection risk; they do not eliminate it.

```text
frontend/                 React UI, OCR, masking, locales and browser tests
backend/app/              API, agents, AI adapter, services, rules and security
backend/tests/            Unit, security, SDK and real MongoDB integration tests
backend/scripts/          Read-only AWS diagnostics, opt-in smoke and health checks
datasets/raw/downloads/   Ignored licensed downloads and provenance
datasets/evaluation/      Ignored frozen masked evaluation artifacts
evaluation/               Download, preprocessing, metrics and bounded comparisons
infrastructure/aws/       Restricted inference IAM template
docs/                     API, privacy, deployment, results and completion reports
```

## Local setup

Use the existing `backend/venv` on Windows with Python 3.14.5. CI and the Vercel preparation target Python 3.14 and Node.js 24. Preserve existing `.env` files; create configuration from blank templates only for a new checkout. Never put credentials in `VITE_*` variables.

```powershell
# From the repository root; optional AI/evaluation requirements keep core pins.
.\backend\venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt -r backend/requirements-ai.txt -r backend/requirements-evaluation.txt
.\backend\venv\Scripts\python.exe -m pip check
cd frontend
npm ci
```

Configure a real MongoDB replica set/Atlas URI and a random JWT secret of at least 48 characters in the ignored `backend/.env`. Atlas must permit the application's network and its application-scoped database account. Transactions support report saving/account deletion. Production requires TLS with certificate verification. There is no fake database or authentication fallback. Full setup and collection/index details are in [backend/README.md](backend/README.md).

Backend, from the repository root:

```powershell
.\backend\venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

Frontend in a separate terminal:

```powershell
cd frontend
npm run dev -- --port 5173 --strictPort
```

Use **http://localhost:5173** and **http://localhost:8000/docs**. Configure the public frontend API URL as `VITE_API_BASE_URL=http://localhost:8000` in ignored `frontend/.env.local`, and backend `FRONTEND_URL=http://localhost:5173`. Use the same hostname for cookies/CORS. Development exposes root, health, readiness and OpenAPI; production hides Swagger/OpenAPI. See the [API reference](docs/api_documentation.md).

## AWS and VirusTotal

AWS remains disabled in the preserved local configuration. Read-only diagnostics do not invoke a model:

```powershell
.\backend\venv\Scripts\python.exe backend/scripts/verify_aws.py --profile scamshield --region us-east-1 --model-id us.amazon.nova-2-lite-v1:0
```

Current diagnostic: `ProfileNotFound`. AWS CLI is also absent. Future setup uses temporary AWS CLI profiles locally and restricted execution roles in production. Verify account/profile access, exact inference destinations, model quotas, invocation logging and retention before enabling AI. The prepared model/profile is `us.amazon.nova-2-lite-v1:0` in `us-east-1`; no automatic global/region fallback occurs. [AWS guide, IAM template and explicit live opt-in instructions](docs/aws_integration.md) explain the process. No live AI accuracy is reported.

VirusTotal requires a server-only API key, `ENABLE_URL_REPUTATION=true`, consent and exact public `REPUTATION_ALLOWED_DOMAINS`. It sends domains only, never full sensitive URLs, queries, messages or images. Queries may become public indicators; keep the allowlist empty until reviewed. Missing information stays `UNVERIFIED`. Live VirusTotal was not used in verification.

## Data security and retention

Users can review/edit/remask content before submitting. Cloud opt-out sends sanitized text to this backend for local rules only, with no Bedrock/reputation call. Original screenshots remain in the browser. Automated masking is best-effort and cannot detect every personal detail.

Registration/login use separate APIs and Argon2 hashes; passwords are never stored in plaintext. Access cookies are HTTP-only, sessions expire, refresh tokens rotate and ownership comes from authenticated identity. Save receipts bind issued reports to the owner; saving requires separate consent and enabled storage. Summary-only saving removes retained text/evidence phrases, including from the immediate UI response. Bulk clearing revokes pending receipts; account deletion removes associated data transactionally. See [privacy behavior](docs/privacy_policy.md) and [threat model](docs/threat_model.md).

## Evaluation and actual results

All four sources were actually downloaded: Mendeley SMS phishing, UCI SMS spam, PhiUSIIL URLs and a public **synthetic** Kannada-inclusive corpus. Licenses, original label mappings, provenance, normalization, deduplication, conflicts, reproducible sampling and frozen holdouts are documented in the [dataset guide](datasets/README.md). No dataset records were sent to Bedrock.

| Local rule task | Evaluation N | Accuracy, UNKNOWN counted incorrect | UNKNOWN |
| --- | ---: | ---: | ---: |
| Mendeley smishing | 1,096 | 39.69% | 566 |
| UCI spam proxy | 1,031 | 38.89% | 514 |
| PhiUSIIL URL-only | 5,000 | 0.82% | 4,835 |
| Kannada synthetic diagnostic | 201 | 53.73% | 0 |

These results show weak recall and limited coverage. The rule fallback is not a production accuracy claim. [Full performance report](docs/model_performance_report.md), [JSON](docs/evaluation_results.json), [CSV](docs/evaluation_results.csv) and confusion matrices include precision, recall, F1, false-positive/miss rates and timing. Future AI-only/hybrid comparisons require explicit credentials, bounded request counts and cost approval; they were not run in this read-only session. Prompts/rules must be improved on development data and evaluated on a fresh untouched test set.

## Tests and deployment

```powershell
.\backend\venv\Scripts\python.exe -m pytest -q backend/tests
.\backend\venv\Scripts\python.exe -m ruff check --config backend/pyproject.toml backend evaluation
cd frontend
npm test
npm run test:browser
npm run test:api
npm run build
npm audit
```

Set `TEST_MONGODB_URI` to a dedicated test replica set/Atlas identity for persistence tests; fixtures create and remove uniquely named disposable databases. Otherwise integration tests are explicitly skipped. All AWS automated tests block/stub network transport. Latest local verification includes **165 backend tests**, eleven frontend unit checks, six browser regressions, seven API browser tests and three real production-bundle/HTTP/Atlas browser flows, with targeted CSP/OCR checks. These are functional/security checks, not detection-accuracy measurements. See the [Vercel verification record](docs/vercel_verification.md). GitHub Actions prepares unit/browser/audit and container-build checks; hosted CI was not run from this workspace.

`docker-compose.yml` is for local development. `compose.production.yml`, `.env.production.example`, frontend/backend Dockerfiles and a private Nginx proxy prepare a same-origin production layout with no published backend/database port. [Deployment and production checklist](docs/deployment.md) and [Cloudflare guide](docs/cloudflare_deployment.md) cover TLS, restricted hosts/CORS, proxy headers, secret injection, plan capabilities, origin protection and release gates. Docker is unavailable here, so container runtime verification and public deployment remain external work. No DNS, public services or paid infrastructure were changed.

For separate **Vercel** projects rooted at `frontend/` and `backend/`, use the [Vercel deployment guide](docs/vercel_deployment.md). The native FastAPI entrypoint reuses the existing app; production frontend calls use relative `/api` forwarding to the supplied backend origin. Native Python dependencies are declared in `pyproject.toml`, locked in `uv.lock`, and checked for version/import compatibility before deployment. Safe environment templates and bounded MongoDB pools are prepared. See the [Vercel verification record](docs/vercel_verification.md) for the checks and remaining hosted verification. AWS credentials are not required for the rule-based demonstration.

For GitHub red checks, follow the [Actions troubleshooting steps](docs/github_actions.md). CI uses a TLS-enabled disposable MongoDB replica set with a validated test CA, preserving the same production TLS requirements tested against Atlas.

Known limits include absent live AWS verification, weak measured fallback detection, synthetic-only Kannada evidence, heuristic masking/language recognition, in-flight cloud cancellation limits, untested production infrastructure and future account recovery/MFA. No security certification, complete prompt-injection protection or free-cloud guarantee is claimed.
