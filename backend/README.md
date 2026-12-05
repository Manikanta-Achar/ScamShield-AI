# ScamShield AI backend

FastAPI with asynchronous PyMongo, MongoDB Atlas, Argon2id passwords, cookie JWT access tokens, rotating refresh sessions, grounded English/Kannada rules, and consent-based report storage. Optional Bedrock/Nova 2 Lite inference now uses the real Strands Agents SDK. AWS stays disabled by default; local scans report `RULE_BASED` without AWS clients or credentials. Install `requirements-ai.txt` into the existing environment only when AI support is wanted; see the [activation guide](../docs/aws_integration.md).

## Setup

Use Python 3.12 or later and a MongoDB replica set (Atlas is supported). Replica-set transactions are required for saving reports and deleting accounts. There is no fake database or authentication fallback.

```powershell
cd backend
# Use the existing environment; create venv only for a new checkout if it is absent.
.\venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements-dev.txt
```

For a new checkout, create `venv` with `python -m venv venv` and create your own ignored `.env` from the blank template. Preserve an existing `.env`; do not overwrite it. Set `MONGODB_URI` and `JWT_SECRET`; the secret must have at least 48 characters. No real credentials are included in source files. Configure Atlas network access, an application-scoped database account, and TLS. The application validates configuration and creates indexes before serving requests; database initialization failures produce sanitized diagnostics and stop startup. The `.env` path is resolved relative to the backend directory rather than the shell's current directory.

Native Vercel builds use the explicit 13 pinned core dependencies in `pyproject.toml` and their `uv.lock`. Keep them aligned with `requirements.txt`; `python scripts/check_runtime_dependencies.py` verifies both manifests, installed versions, critical imports and the telemetry API. This build check prevents shipping a function missing `httpx` or another required core package. A dedicated CI job installs a clean core-only uv environment and imports the native entrypoint. Optional AI/evaluation dependencies remain separate.

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

Development Swagger is at `http://localhost:8000/docs`. For automatic development reloads, add `--reload --reload-dir app` to the command above. Production disables `/docs` and `/openapi.json`. OpenAPI describes JSON models; cookie/CSRF authentication is demonstrated below. Swagger's default Try it out does not bootstrap CSRF headers automatically. See the [runtime debugging report](../docs/runtime_debugging.md) for the tested dependency pins and startup verification.

Alternatively, from the project root, export a random `JWT_SECRET` in your shell and run `docker compose up --build`. This starts an isolated local replica set and backend; the database has no host port and the API binds to host loopback. This Compose configuration is for development, not a production deployment.

## Frontend integration

Set `frontend/.env.local` to `VITE_API_BASE_URL=http://localhost:8000` and use `http://localhost:5173` in the browser. Use the same hostname throughout: mixing `localhost` and `127.0.0.1` breaks SameSite cookies. Set `FRONTEND_URL` to the exact frontend origin. Keep AWS and VirusTotal keys exclusively on the server.

The frontend now bootstraps a signed CSRF token, sends `X-CSRFToken`, rotates expired sessions once, preserves backend-masked text and the signed save receipt, and labels rule-based reports. Account deletion adds `X-Confirm-Account-Deletion: DELETE` after the existing confirmation dialog. Privacy storage controls now update the backend. Registration leaves optional storage off.

Set `ENABLE_REPORT_STORAGE=true` if storage should be offered, then enable **Allow report storage** in the authenticated privacy center before saving. Saving requires a separate consent and a valid receipt issued within `SCAN_RECEIPT_MINUTES` (default 15). Summary-only storage is the default; sanitized content and evidence phrases are omitted. API clients may explicitly set `retain_content:true` with storage consent. The UI uses the summary-only default.

## API testing example

This Python client uses the actual server, not a mocked service. Supply a test account and credentials interactively or via your own environment; avoid logging passwords or cookie jars.

```python
import getpass
import httpx

with httpx.Client(base_url="http://localhost:8000") as client:
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    client.headers["X-CSRFToken"] = csrf
    credentials = {"email": input("Email: "), "password": getpass.getpass()}
    # Register once if necessary:
    # client.post('/api/auth/register', json={**credentials, 'name': 'Test User'}).raise_for_status()
    login = client.post("/api/auth/login", json=credentials)
    login.raise_for_status()
    client.headers["X-CSRFToken"] = login.json()["csrf_token"]
    print(client.get("/api/auth/me").json()["user"]["id"])
    result = client.post(
        "/api/scan/text",
        json={
            "text": "Your account will be blocked within 2 hours. Share your OTP immediately.",
            "language": "en",
            "consent": True,
        },
    )
    result.raise_for_status()
    print(result.json()["analysis_mode"], result.json()["risk_level"])
    client.post("/api/auth/logout", json={}).raise_for_status()
```

## Verification

```powershell
.\venv\Scripts\python.exe -m pytest -q -m "not integration"
# Use a dedicated local test replica set, never a production database:
$env:TEST_MONGODB_URI = "mongodb://127.0.0.1:27019/?replicaSet=scamshieldtest"
.\venv\Scripts\python.exe -m pytest -q
.\venv\Scripts\python.exe -m ruff check .
.\venv\Scripts\python.exe -m pip check
.\venv\Scripts\python.exe -m pip_audit --local
```

Integration fixtures create uniquely named `sst_*` databases (36 bytes, within Atlas shared-tier limits) and remove those databases after each test. They exercise real PyMongo/MongoDB operations and transactions. Only cloud/reputation services and explicit outage scenarios are mocked. Without `TEST_MONGODB_URI`, integration tests are explicitly skipped. If Windows denies access to pytest's shared temporary directory, use a dedicated workspace directory with `--basetemp=.local/pytest-temp`; it must contain only disposable test files. See the [API reference](../docs/api_documentation.md), [security architecture](../docs/architecture.md), [Cloudflare deployment guide](../docs/cloudflare_deployment.md), and [AWS adapter guide](../docs/aws_integration.md).

The runtime pins FastAPI 0.165.1, Starlette 1.10.0, Uvicorn 0.55.0, and OpenTelemetry API 1.45.3. OpenTelemetry 1.46.0 changes the logger factory's optional arguments to keyword-only, which is incompatible with FastAPI 0.165.1's native telemetry calls. Keep these versions together until the framework supports that API change. `pip check` alone cannot detect this signature mismatch; HTTP regression tests cover it. PyMongo includes SRV support through its normal `dnspython` dependency; do not add the deprecated `[srv]` extra.

## Configuration and collections

All supported settings are documented in `.env.example`. Required: `MONGODB_URI`, a strong `JWT_SECRET`. Production also requires `COOKIE_SECURE=true`, HTTPS `FRONTEND_URL`, and explicit `ALLOWED_HOSTS`. `ENABLE_SENSITIVE_LOGGING=true` is rejected. CORS accepts one configured origin. Host/proxy restrictions are deployment-specific.

- `users`: normalized unique email, Argon2id hash, profile, language, optional-storage preference, timestamps.
- `scan_reports`: owner-scoped, explicitly saved sanitized report summaries; indexed by owner/date and owner/risk, TTL on expiration.
- `refresh_sessions`: hashed rotating refresh tokens, used-token hashes for replay detection, revocation, absolute expiration, TTL.
- `scan_receipts`: short-lived owner-bound keyed digests and consumption state; no input, summary, or screenshot content.
- `rate_limits`: shared atomic minute buckets keyed with HMAC; no raw IP addresses, two-minute TTL.

Expiration is enforced in application queries as well as MongoDB TTL indexes, because TTL cleanup is asynchronous. Clearing history consumes outstanding receipts. Deleting accounts transactionally removes users, reports, receipts, and sessions. Operational rate buckets contain no recoverable user/IP identifiers and expire independently.

## Limits

For native Vercel deployment, set the project root to `backend`, use Python 3.14 and the re-exported `main.py` entrypoint. Native ASGI lifespan initializes/reuses the MongoDB pool; no separate permanent Uvicorn command is required on the host. The `.env.vercel.example` template lists all Settings fields with server-only production configuration, AWS disabled and a small per-instance pool. See the [complete Vercel guide](../docs/vercel_deployment.md) and [verification record](../docs/vercel_verification.md). Keep optional AI/evaluation requirements outside the core deployment; all existing local development commands remain available.

Rules and backend risk scores are heuristics, not model accuracy or calibrated probability. Masking can miss arbitrary secrets; it complements browser masking and manual review. English/Kannada, mixed and romanized language detection and OCR accuracy are not certified. Reputation is optional, domain-only and read-only; `NO_KNOWN_THREATS` does not establish safety. No suspicious URL is visited or resolved. Live AWS access, model quality, production origin firewalling, TLS, Atlas credentials/backups, edge protection, monitoring and account recovery remain operator responsibilities. This implementation is not a security audit or certification.
