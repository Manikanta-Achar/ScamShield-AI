# ScamShield AI backend implementation report

Historical backend/AI integration revision. Latest whole-project verification (**158 backend tests**), real dataset results, UI fixes and remaining external requirements are in the [completion report](completion_report.md) and [performance report](model_performance_report.md).

Backend and optional AI integration verified on 5 December 2026. The application works against real MongoDB Atlas. AI remains disabled locally; actual Strands/Bedrock SDK execution is tested with stubbed AWS transport. Production deployment and live AWS access require operator configuration and review; this report does not certify deployment security or detection accuracy.

## Completed behavior

- FastAPI application factory/lifespan, asynchronous PyMongo connection/index lifecycle, liveness/readiness, development OpenAPI, restricted CORS/hosts, structured content-free logging, safe error responses, and API version metadata.
- Registration, normalized unique email, Argon2id passwords, JWT access cookies, hashed opaque refresh sessions, atomic rotation, replay revocation, logout, current user, recent-auth confirmation, and transactional account/data deletion.
- Strict JSON text/URL/OCR-text scans, English/Kannada rule findings with actual evidence, configurable heuristic risk, curated bilingual guidance, secondary sensitive-value masking, explicit consent, and truthful processing/privacy metadata.
- Safe public URL syntax parsing and local indicators without target DNS resolution, HTTP requests, downloads, or execution. Optional fixed-endpoint VirusTotal lookups require exact operator-approved public domains; absent information remains unverified.
- Signed report issuance receipts, content-free transient digests, explicit save consent and storage preference, summary-only default, optional sanitized-content retention, owner-scoped history, pagination, filters, literal search, expiration, single/all deletion, and real dashboard aggregates.
- User profile/language/privacy APIs; shared atomic MongoDB rate limits for authentication/scans/save/cloud usage; request/body/input/deadline/concurrency/retry bounds; documented private-origin/Cloudflare deployment.
- Actual Strands 1.69.0 Agent/BedrockModel integration with Boto3/Botocore 1.44.18, lazy credentials, per-scan isolated conversations, five restricted read-only tools, enforced turn/tool/token/transport/deadline limits, bounded worker concurrency, strict output grounding, backend-controlled scores and genuine local fallback.
- Minimal frontend compatibility changes: CSRF bootstrap and one-time refresh, backend text/receipt preservation, storage preference integration, analysis label, and account-deletion navigation. Existing UI routes, features, local OCR, localization, and explicit demo behavior remain available.

## Validation results

| Check | Result |
| --- | --- |
| Backend Pytest suite | **140 passed** against real MongoDB Atlas; AWS transport stubbed and blocked from live network |
| Frontend security/unit tests | **7 passed** |
| Existing Chrome browser regressions | **6 passed**, including local OCR and mobile/Kannada layouts |
| Intercepted API contract browser tests | **3 passed**; test-only HTTP fixtures, including local OCR confidence and AI evidence-source saving |
| Real Chrome → FastAPI → MongoDB flow | **1 passed**, no API interception; authentication/privacy/scanning/deletion with current operator storage policy. Actual saved-report/receipt persistence is also covered by Atlas Pytest tests |
| Frontend production build | Passed |
| Ruff | Passed |
| Dependency consistency | `pip check` passed |
| Published-advisory audit | Expanded installed dependency set: `pip-audit --local --vulnerability-service osv --timeout 10` passed with no known vulnerabilities; PyPI endpoint timed out |
| Source credential/size check | Passed; ignored local configuration/dependencies/artifacts excluded |

Real MongoDB Atlas integration tests exercise ownership, receipt tampering, consent, JWT expiration/refresh replay, rate limits, retention, deletion, statistics, transactions and SDK-generated evidence/metadata through signed saves. SDK tests exercise official Agent/BedrockModel execution, approved/rejected tools, per-scan isolation, output validation, missing/expired credentials, denied access, throttling and limits with blocked/stubbed AWS transport. Unit tests cover masking, SSRF, languages, OCR uncertainty, receipts and offline metrics. MongoDB is not mocked in persistence tests. No live AWS/Bedrock/VirusTotal request or dataset accuracy benchmark was performed.

## Installed dependencies

The existing `backend/venv` contains FastAPI 0.165.1, Starlette 1.10.0, OpenTelemetry API 1.45.3, Uvicorn 0.55.0, PyMongo 4.20.2, Pydantic 2.14.4, Pydantic Settings 2.16.4, PyJWT 2.15.1, Argon2-CFFI 25.1.0, HTTPX 0.29.0, Python-dotenv 1.2.4, Email-validator 2.4.0, and IDNA 3.21. Development tools include Pytest 9.2.0, Pytest-asyncio 1.5.0, Ruff 0.17.6, and Pip-audit 2.10.1. Runtime requirements pin the tested direct dependencies and telemetry compatibility boundary. Python 3.14 was used locally; Docker/CI target Python 3.12. See the [runtime debugging report](runtime_debugging.md) for the diagnosed dependency mismatch and actual Atlas/HTTP/browser verification. Docker builds and hosted GitHub Actions were configured but not executed locally because Docker is not installed.

Optional AI packages installed into the same `backend/venv`: `boto3==1.44.18`, `botocore==1.44.18`, `strands-agents==1.69.0`, `opentelemetry-sdk==1.45.3`, and instrumentation/threading/semantic-conventions `0.66b3`. The tested core runtime versions were preserved. The selected future IAM Identity Center SSO method does not require Python AWS CRT.

## AI integration file inventory

The revision fills existing scaffold modules and updates the working services instead of introducing a second application.

| Files | Behavior |
| --- | --- |
| `backend/app/agents/scam_agent.py`, `agent_factory.py`, `agent_tools.py` | Real isolated Agent, lazy factory and five scan-scoped tools |
| `backend/app/ai/bedrock_client.py`, `model_config.py`, `prompt_templates.py`, `response_validator.py` | Real BedrockModel, transport/SDK limits, trusted prompt, strict grounded output |
| New `backend/app/ai/private_telemetry.py` | Public NoOp tracing configuration; fail closed with other providers |
| `backend/app/config/aws_config.py`, `settings.py`, `backend/.env.example` | Non-secret region/model/profile and disabled defaults; actual `.env` untouched |
| `backend/app/services/scam_service.py`, `risk_service.py`, `language_service.py`, `report_service.py` | Pipeline, backend scores, languages/OCR uncertainty, signed metadata persistence |
| `backend/app/schemas/report_schema.py`, `routes/scan_routes.py`, `routes/health_routes.py`, `main.py` | Compatible metadata, confidence, capability status, controller shutdown |
| `backend/app/security/jwt_handler.py`, `secure_logging.py`, `rules/risk_weights.json` | Compact Unicode receipts, safe logs, contextual signal weight |
| New `backend/requirements-ai.txt`, updated `backend/Dockerfile`, `.github/workflows/ci.yml` | Optional pinned SDK packages, optional AI image, CI SDK coverage |
| New `backend/scripts/smoke_bedrock.py` | Synthetic live probe requiring explicit opt-in |
| New `backend/tests/test_bedrock_agents.py`, `test_ai_boundaries.py`; updated `test_privacy.py` | Official SDK transport stubs, policy/limits/output/privacy/evaluation tests |
| `frontend/src/components/ScreenshotScanner.jsx`, `utils/ocrExtractor.js`, `pages/Scan.jsx`, `services/scanService.js` | Local OCR confidence without image upload; manual-edit invalidation |
| `frontend/src/pages/ScanResult.jsx`, `services/reportService.js`, `services/api.js`, `locales/en.json`, `locales/kn.json` | Actual mode, AI status, evidence source, cloud flags, language and uncertainty |
| `frontend/tests/browser/api.spec.js`, `app.spec.js`, `live.spec.js` | AI/receipt/OCR boundaries, local-only OCR interval and real mode labels |
| `evaluation/preprocess_dataset.py`, `evaluate_model.py`, `calculate_metrics.py`, `datasets/README.md`, `.gitignore` | Masked CSV/TSV adapters, offline predictor interface, abstention-aware metrics; private artifacts ignored |
| `infrastructure/aws/iam-policy.json`, new `docs/aws_integration.md`, README/API/architecture/privacy/project docs | Least-privilege template, future activation, current behavior and limitations |

All five tools are read-only: phishing patterns, safe URL patterns, permitted VirusTotal domain observations, maintained organisation-domain comparisons and curated recommendations. The SDK/Bedrock code is implemented and automated SDK tests pass, but actual live AWS authorization, model behavior and measured accuracy remain unverified.

## Endpoints and database

The [API reference](api_documentation.md) lists all **27 implemented endpoints**, request formats, cookie/CSRF handling, filters, errors, and report save proof. Collections are `users`, `scan_reports`, `refresh_sessions`, `scan_receipts`, and `rate_limits`. The [backend README](../backend/README.md) documents fields/indexes, setup, startup commands, configuration, and test reproduction. The [security architecture](architecture.md), [threat model](threat_model.md), and [privacy behavior](privacy_policy.md) explain the trust and retention boundaries.

## Files changed

Implemented the existing files under `backend/app/config/`, `routes/`, `models/`, `schemas/`, `repositories/`, `services/`, `security/`, `middleware/`, `dependencies/`, `rules/`, `utils/`, `agents/`, and `ai/`, plus `app/main.py`, the existing seven backend test modules, requirements, environment template, Dockerfile, and backend ignore file.

Added necessary files: `backend/app/routes/dashboard_routes.py`, `backend/app/security/csrf.py`, `backend/README.md`, `backend/.dockerignore`, `backend/pyproject.toml`, `backend/requirements-dev.txt`, `backend/tests/conftest.py`, `test_configuration.py`, `test_reports.py`, and `backend/scripts/check_repository.py` / `init_test_mongo.py`.

Updated root `README.md`, `docker-compose.yml`, `.github/workflows/ci.yml`, `docs/api_documentation.md`, `architecture.md`, `privacy_policy.md`, `threat_model.md`, and this report. Added `docs/aws_integration.md` and `docs/cloudflare_deployment.md`.

Frontend compatibility changes: `src/services/api.js`, `authService.js`, `reportService.js`, `src/context/AuthContext.jsx`, `src/pages/PrivacyPolicy.jsx`, `ScanResult.jsx`, both locale JSON files, `README.md`, `package.json`, `playwright.config.js`, and API browser fixtures. Added `playwright.live.config.js` and `tests/browser/live.spec.js`. Dependency/build output, local OCR binaries, screenshots, temporary database files, and credential recovery configuration remain ignored.

## Startup and required configuration

From `backend/`, install `requirements-dev.txt` into the existing `venv`. Preserve the configured `.env`. For a new deployment, configure a real MongoDB replica-set URI and a strong random JWT secret using your local environment or a manually maintained ignored configuration. Then run:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

Required: `MONGODB_URI`, `JWT_SECRET` (at least 48 characters with sufficient diversity). Production additionally requires HTTPS `FRONTEND_URL`, secure cookies, and explicit allowed hosts. See `.env.example` for all rate, concurrency, retention, cookie, feature, and provider options. `ENABLE_REPORT_STORAGE` is off by default. Never put real credentials in `.env.example` or `VITE_*` variables.

Credentials were found in the tracked example during development. The original user-supplied configuration was preserved in ignored `backend/.local/user-supplied-config`; the tracked template was restored to blank credential settings. Those values appeared in diagnostic output and should be rotated. They were not used for cloud tests or committed/pushed by this implementation.

## Remaining integration and limits

The [AWS integration guide](aws_integration.md) documents implemented SDK behavior, installed versions, the least-privilege IAM policy template, temporary credentials, exact future activation, synthetic opt-in smoke test and provider logging/retention review. Remaining AWS work requires an account, restricted role, source/profile/destination approval, model access/quota, budgets and explicit live verification. Live VirusTotal requires an API key and exact public-domain allowlist. No AWS or Cloudflare infrastructure was provisioned; the existing Atlas configuration was preserved.

Masking and risk weights are best-effort heuristics; scores are not fraud probabilities or accuracy. Language detection distinguishes English, Kannada, mixed, romanized Kannada and unknown heuristically; requested explanation language remains separate. No malicious destination is visited. Browser checks cover Chrome only. Multi-instance concurrency, HTTPS/proxy setup, Atlas failover/backups and live provider behavior require deployment testing. In-flight synchronous cloud requests cannot be recalled, but retain worker capacity and cannot issue subsequent calls after cancellation. Email verification, recovery and MFA remain future account features. Offline CSV/TSV preprocessing, predictor interfaces and metrics are implemented; dataset collection and full benchmarking remain future work.
