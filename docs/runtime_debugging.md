# Startup and runtime fixes

Verified on 4 December 2026 using the existing `backend/venv` and Python 3.14.5. The existing backend `.env` credentials and feature settings were preserved. All installations and Python tests used that environment; neither virtual environment was recreated or deleted.

## Root causes and fixes

1. **HTTP 500 before routes execute:** reproduced with a minimal real FastAPI application, for both `/` and `/favicon.ico`. FastAPI 0.165.1 calls `_logs.get_logger(name, version, provider, schema_url=...)`. OpenTelemetry API 1.46.0 made optional logger arguments keyword-only and changed the compatibility module. This is an upstream runtime API mismatch despite valid declared version requirements and a passing `pip check`. [OpenTelemetry's 1.46.0 release notes](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.46.0) explicitly describe the breaking change; [FastAPI 0.165.1's dependency metadata](https://github.com/fastapi/fastapi/blob/0.165.1/pyproject.toml) has no upper telemetry bound. Pinning API **1.45.3** restores the expected signature. FastAPI, Starlette, and Uvicorn remain unchanged. No installed library source was edited or monkey-patched.
2. **Settings Boolean and indentation:** `ENABLE_SENSITIVE_LOGGING` is a Boolean field, with one correctly indented post-parse field validator that rejects true. Textual `.env` values `false`, `False`, `0`, and `off` become false; true-like values are rejected. Settings now resolve `backend/.env` by module location, independent of the working directory. A `Literal[False]` field should not be used for an environment-string Boolean security flag. The current source compiles and passes formatting/lint and settings regressions.
3. **MongoDB initialization:** the configured application Atlas database passed repeated pings, required index inspection, and transaction-capable topology checks. Its earlier startup failure could not be reproduced. Startup failures now return fixed diagnostics distinguishing authentication, permissions, duplicate/conflicting indexes, invalid settings, DNS, TLS, and server-selection timeouts without exposing provider text or connection values. Full Atlas testing discovered a separate fixture bug: `scamshield_test_` plus a UUID produced a **48-byte** name; this cluster permits **38 bytes**. The test prefix is now `sst_`, producing 36-byte names. Windows also denied pytest's shared temp directory; a fresh workspace-only temp path was used for the full run without changing system permissions.
4. **AWS-free operation:** disabled Bedrock leaves the application agent unset and never invokes the agent factory. No AWS account, credentials, SDK initialization, or model configuration is required when `ENABLE_BEDROCK=false` and rules are enabled. Real scans return `RULE_BASED` and report that cloud processing was not used. The future adapter remains available when explicitly enabled.
5. **Environment/dependencies:** runtime requirements now pin the tested direct dependencies and telemetry compatibility boundary. `pymongo[srv]` was replaced with `pymongo`; the installed driver already depends on `dnspython`. Existing runtime versions other than OpenTelemetry were retained. Test/audit tools were installed into `backend/venv`.
6. **Frontend:** the API URL was absent. An ignored public-only `frontend/.env.local` now sets `VITE_API_BASE_URL=http://localhost:8000`. The browser must use `http://localhost:5173`, matching the configured CORS origin and cookie hostname. No frontend component was redesigned. Live-test configuration now accepts an existing frontend URL and supports verifying the operator-disabled storage policy without enabling it.

## Dependency versions

| Package | Before | Tested after |
| --- | --- | --- |
| FastAPI | 0.165.1 | 0.165.1 |
| Starlette | 1.10.0 | 1.10.0 |
| Uvicorn | 0.55.0 | 0.55.0 |
| OpenTelemetry API | 1.46.0 | **1.45.3** |
| Pydantic | 2.14.4 | 2.14.4 |
| Pydantic Settings | 2.16.4 | 2.16.4 |
| PyMongo | 4.20.2 | 4.20.2, without deprecated extra |
| HTTPX | 0.29.0 | 0.29.0 |

Other direct runtime dependencies are pinned in `backend/requirements.txt`. The signature mismatch was diagnosed from the installed callable and FastAPI callsite, not from speculative version changes. Both Python 3.14 support and dependency metadata were inspected.

## Verification

| Real HTTP request | Result |
| --- | --- |
| `GET /` | 200 |
| `GET /api/health` | 200 |
| `GET /api/ready` | 200, real Atlas ping |
| `GET /docs` | 200 |
| `GET /openapi.json` | 200 |
| `GET /favicon.ico` | 404, expected for an API without a favicon route |
| Unauthenticated `GET /api/auth/me` | 401 |
| Allowed frontend CORS preflight | 200 with exact origin and credentials support |
| Synthetic registration/login/current user | 201 / 200 / 200 |
| All five authenticated dashboard endpoints | 200 |
| Text / URL / screenshot-text scans | 200, genuine `RULE_BASED` |
| Cloud metadata URL | 422 |
| Missing analysis consent | 403 |
| Synthetic account deletion | 200, followed by unauthorized session |

The no-reload API was started and tested on port 8001 because the existing port-8000 server was already running in reload mode. A separate `--reload --reload-dir app` instance was then tested on port 8001, including an actual source-change restart. The main application remains connected to Atlas. The local MongoDB instance briefly started while diagnosing test isolation is not used by the application or by the final full Atlas test run.

**Automated backend result: 86 passed against real Atlas**, with no skipped integration tests and disposable databases removed by the fixtures. Cloud/reputation boundary failures are mocked; MongoDB persistence, transactions, ownership and deletion are real. **Chrome live integration: passed** against the running React and Atlas API, including registration, cookie/CSRF login, masking, rule analysis, operator-disabled storage, and account deletion. The test uses no API interception. All seven frontend security/unit tests and the production build passed. `pip check`, Ruff, and source credential checks pass; the final `pip-audit --local` reported no known vulnerabilities. Required privacy, ownership, CSRF, rate limiting, masking, and report-storage consent behavior remain enforced.

Live VirusTotal requests were not enabled by the existing configuration. The enabled integration is covered with mocked fixed-endpoint responses and unavailable-provider cases. No keys or domain allowlists were changed. Bedrock/Strands inference remains future integration work, not an implemented cloud workflow.

## Changed files for this debugging task

- `backend/requirements.txt`: tested pins and removal of `[srv]`.
- `backend/app/config/settings.py`: clean Boolean validator/imports and stable `.env` path.
- `backend/app/config/database.py`: sanitized diagnostic classification.
- `backend/app/main.py`: sanitized startup errors and no cloud-agent construction when disabled.
- `backend/tests/conftest.py`: Atlas-compatible disposable database names.
- `backend/tests/test_configuration.py` and new `test_http_runtime.py`: settings, HTTP telemetry, AWS-disabled, and diagnostics regressions.
- `backend/README.md`, `docs/project_report.md`, and this report: correct environment, commands and verified results.
- `frontend/playwright.live.config.js` and `tests/browser/live.spec.js`: configurable real-runtime browser verification without changing storage policy.
- Ignored `frontend/.env.local`: public API URL only. Existing `backend/.env` is unchanged.

Temporary diagnostic scripts and output live only in ignored `backend/.local/`. They are not application modules or committed credential files.

## Run locally

Backend, from the project root:

```powershell
cd backend
.\venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements-dev.txt
.\venv\Scripts\python.exe -m pip check
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

After confirming responses, add `--reload --reload-dir app` for development. Stop an existing server before starting another on the same port. Keep the existing `.env`; no AWS values are needed for rule-based operation.

Frontend, in another terminal from the project root:

```powershell
cd frontend
npm run dev -- --port 5173 --strictPort
```

Open `http://localhost:5173` and `http://localhost:8000/docs`. Use `localhost` consistently; opening the frontend at `127.0.0.1` would not match the currently configured exact CORS origin. Report storage remains disabled by the operator's unchanged `.env` setting. No remaining startup/HTTP errors were found in the verified flows.
