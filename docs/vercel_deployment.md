# ScamShield AI: two Vercel projects

Prepared on 5 December 2026. The supplied backend origin is `https://scam-shield-ai-smoky.vercel.app`; frontend API forwarding now targets it. The initial deployment reported a missing `httpx` package. The source fix declares and locks all core dependencies and checks imports before deployment. Redeploy the corrected source and verify health/readiness before using the public application. No AWS inference or paid infrastructure is required.

The demonstration runs with genuine rules and no AWS credentials. Detection quality remains limited as measured in the [performance report](model_performance_report.md). Rule results remain labelled **Rule-Based Analysis**.

## Architecture and project settings

```text
Browser: frontend production domain
  React/Vite + local masking + local Tesseract.js OCR
  /api/* -> frontend Vercel external rewrite, preserving /api/*
            -> backend Vercel FastAPI function -> MongoDB Atlas over TLS
```

| Setting | Backend project | Frontend project |
| --- | --- | --- |
| Git repository | Same ScamShield-AI repository | Same ScamShield-AI repository |
| Root Directory | `backend` | `frontend` |
| Framework preset | FastAPI | Vite |
| Runtime | Python **3.14**, from `.python-version` | Node.js **24.x**, from `package.json` |
| Entrypoint | `main.py` re-exports `app.main.app` | `index.html` / Vite |
| Install | Native uv installation from `pyproject.toml` and `uv.lock` | `npm ci --include=dev` |
| Build | `python scripts/check_runtime_dependencies.py` from `vercel.json` | `npm run build:vercel` |
| Output Directory | Leave native/default; do not set `dist` | `dist` |
| Function setting | `main.py`: `maxDuration=60` | Static frontend; external API rewrite |

The entrypoint reuses the existing app. The local command `python -m uvicorn app.main:app --app-dir backend` remains valid. There are no legacy `@vercel/python` builders, competing `routes`, adapter-created apps, or user-managed persistent server commands. Native Vercel handles the ASGI lifecycle. Use the automatic Python installer; clear an old custom Install Command override. The short Build Command verifies package versions/imports and the telemetry API, without connecting to MongoDB or AWS. [Vercel FastAPI support](https://vercel.com/docs/frameworks/backend/fastapi), [Python runtime](https://vercel.com/docs/functions/runtimes/python).

## 1. Review and upload to GitHub

The previous project is already on GitHub; these new Vercel preparation changes need a separate review and authorized push. From the repository root:

```powershell
git status --short
.\backend\venv\Scripts\python.exe backend\scripts\check_repository.py
git diff --check
# Review the changed source/configuration and safe templates before staging.
git add .
git diff --cached --stat
git commit -m "Prepare separate Vercel frontend and FastAPI deployments"
git push origin main
```

Do not force-add ignored files. Actual `.env`, `.vercel/`, virtual environments, local tools, downloads, generated datasets, logs, and build output stay out of Git. Vercel ignores separately exclude local secrets and development files from source uploads; backend function exclusions also remove tests, tooling, and optional dependency manifests. Safe `.env*.example` templates remain available in GitHub.

## 2. Create the project records and collect actual domains

1. In Vercel, import the repository for **two separate projects**, with the roots shown above. Confirm their assigned production domains in Project Settings / Domains.
2. Collect the actual frontend HTTPS origin and backend HTTPS origin. Use stable production aliases, not another project's domain. All `PROJECT_URL` text in this guide/templates is a placeholder.
3. Configure the backend environment before its successful deployment. Configure the frontend rewrite before its successful deployment. If importing starts an initial build before these values are available, stop it or let the configuration check fail, finish setup, then redeploy. The frontend guard deliberately prevents a successful deployment with the placeholder API host.

No existing Vercel account configuration, paid capacity, or domains are assumed. Use a separate database/configuration for preview environments. The production frontend origin must match the browser's URL exactly.

## 3. Backend environment variables

Use **backend Project Settings -> Environment Variables**, scoped to Production. The complete Settings list is also supplied as [`backend/.env.vercel.example`](../backend/.env.vercel.example). The application reads values from its environment, not a committed credentials file.

Set `MONGODB_URI` privately to your existing verified Atlas URI. Set `JWT_SECRET` privately to a strong random secret of at least 48 characters with at least 16 distinct characters; keep it consistent across instances and ordinary redeployments. Do not paste either into chat, screenshots, logs, frontend variables, or Git. Preserve the local `backend/.env`.

The confirmed frontend is `https://scam-shield-ai-mrj7.vercel.app` and backend is `https://scam-shield-ai-smoky.vercel.app`. The safe backend template now contains these public domains. For these projects, configure the **backend Production** environment with:

```dotenv
APP_ENV=production
FRONTEND_URL=https://scam-shield-ai-mrj7.vercel.app
COOKIE_SECURE=true
COOKIE_SAMESITE=lax
ALLOWED_HOSTS=["scam-shield-ai-smoky.vercel.app","scam-shield-ai-mrj7.vercel.app"]
```

`FRONTEND_URL` is the browser's origin, without `/register` or another page path. A healthy `/api/ready` does not imply registration is permitted: the backend separately checks the POST request's `Origin`. A mismatched value returns 403 `Origin is not allowed` and a CORS preflight returns 400 `Disallowed CORS origin`. After saving changes, redeploy the backend and verify that its production domain points to that new deployment. Updating only the frontend project does not configure the backend function.

Replace `FRONTEND_PROJECT_URL` with the **hostname assigned to the frontend** and `BACKEND_PROJECT_URL` with the **hostname assigned to the backend**. `FRONTEND_URL` includes `https://`; entries in `ALLOWED_HOSTS` are JSON hostname strings without a scheme, path, or wildcard. Include any exact backend deployment hostname you intend to test directly, or use the stable backend production alias.

On Vercel, enable **Settings -> Environment Variables -> Enable access to System Environment Variables**. When `VERCEL=1` and `VERCEL_ENV` is `production` or `preview`, the backend also accepts the exact hostnames from `VERCEL_PROJECT_PRODUCTION_URL` and `VERCEL_URL`. This covers the assigned production alias and current deployment URL without allowing other Vercel projects. Request headers never expand this list. Keep explicit `ALLOWED_HOSTS` for any additional custom/frontend domains and for non-Vercel hosting. [Vercel system variable reference](https://vercel.com/docs/environment-variables/system-environment-variables).

```dotenv
APP_NAME=ScamShield-AI
APP_ENV=production
MONGODB_URI=
MONGODB_DB_NAME=scamshield
DATABASE_TIMEOUT_MS=5000
MONGODB_MAX_POOL_SIZE=10
JWT_SECRET=
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30
REFRESH_EXPIRE_DAYS=7
FRONTEND_URL=https://FRONTEND_PROJECT_URL
ALLOWED_HOSTS=["BACKEND_PROJECT_URL","FRONTEND_PROJECT_URL"]
COOKIE_SECURE=true
COOKIE_SAMESITE=lax
ACCESS_COOKIE_NAME=scamshield_access
REFRESH_COOKIE_NAME=scamshield_refresh
CSRF_COOKIE_NAME=csrftoken
ORIGIN_VERIFY_SECRET=
ENABLE_BEDROCK=false
ENABLE_RULE_BASED_FALLBACK=true
ENABLE_SENSITIVE_LOGGING=false
ENABLE_URL_REPUTATION=false
VIRUSTOTAL_API_KEY=
REPUTATION_ALLOWED_DOMAINS=[]
AWS_PROFILE=
AWS_REGION=
BEDROCK_MODEL_ID=
ENABLE_REPORT_STORAGE=true
REPORT_RETENTION_DAYS=30
SCAN_RECEIPT_MINUTES=15
MAX_INPUT_LENGTH=10000
MAX_BODY_BYTES=65536
MAX_PROCESSING_SECONDS=30
EXTERNAL_API_TIMEOUT=5
EXTERNAL_API_RETRIES=1
MAX_CONCURRENT_REQUESTS=32
MAX_CONCURRENT_AI=2
AI_MAX_TOKENS=1200
AI_MAX_STEPS=3
AI_MAX_TOOL_CALLS=3
RATE_LIMIT_PER_MINUTE=20
AUTH_RATE_LIMIT_PER_MINUTE=10
REPORT_RATE_LIMIT_PER_MINUTE=20
EXTERNAL_RATE_LIMIT_PER_MINUTE=5
MAX_URLS_PER_SCAN=5
HOST=127.0.0.1
PORT=8000
```

`HOST` and `PORT` are local Uvicorn settings; Vercel's native runtime owns its listener. The AI limits remain in place for future integration and cause no AWS calls while Bedrock is off. Leave `ORIGIN_VERIFY_SECRET` empty: an ordinary external rewrite does not inject `X-Origin-Verify`. A nonempty value without an actual trusted proxy that injects the matching header causes every request to fail.

`ENABLE_REPORT_STORAGE=true` makes saving available for the demonstration. New accounts still start opted out; the save dialog explicitly enables account storage and saves a summary only after confirmation. Original messages/evidence excerpts are excluded by default. To prohibit optional saving entirely, set this variable false and redeploy; statistics then stay based on any existing saved reports.

## 4. Atlas access and serverless lifecycle

Use a database user restricted to the application's database with the CRUD, transaction and index permissions the application needs. Preserve SRV/TLS verification; do not enable `tlsInsecure`, invalid-certificate options, or `tls=false`. Use a replica set/Atlas deployment because report issuance, saving, and account deletion use transactions.

Prefer narrowly allowlisted outbound addresses or an approved private-network arrangement. Ordinary Vercel function egress uses changing IPs; Static IPs are a separately priced Pro/Enterprise option. No such service is created here. [Vercel egress options](https://vercel.com/academy/optimize-your-vercel-account/backend-egress).

If a free demonstration cannot use stable allowlisted egress, the operator may choose Atlas `0.0.0.0/0`. That permits connection attempts from the entire IPv4 internet; TLS and database authentication still apply, but the network restriction is much weaker. Use a separate least-privilege demo database user, a strong unique password, only synthetic demonstration data, and monitor access. Remove the broad rule and rotate that demo credential when finished. This preparation does not modify Atlas's network access list. [Atlas IP access lists](https://www.mongodb.com/docs/atlas/security/ip-access-list/).

Each warm process initializes one asynchronous PyMongo pool during native FastAPI lifespan and reuses it. Concurrent startup callers share initialization. Failed initialization closes the pool and fails closed; repeated starts can retry. The Vercel template limits each pool to 10, uses zero minimum connections, a 60-second idle timeout, and a bounded checkout wait. Local defaults retain the existing maximum of 50. Many function instances can still exhaust Atlas's connection limit; monitor the cluster and reduce concurrency/pool size when needed. [PyMongo pool settings](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/connect/connection-options/connection-pools/).

Indexes are ensured at startup with matching idempotent definitions: unique email/refresh token, owner/report lookup, and TTL indexes for sessions, receipts, reports and rate buckets. Conflicting indexes or missing permissions are deployment errors; no indexes/data are dropped to hide them. Application queries enforce expiry even before MongoDB's asynchronous TTL cleanup runs.

Sessions, refresh rotation/revocation, save receipts and report history live in Atlas. The same JWT secret and database allow one instance to issue a report and another to save it. Rate buckets use atomic MongoDB updates shared across instances. The active-request count and AI semaphore are only per-instance resource controls. Authentication keys use the ASGI peer address; proxy/NAT traffic can share a bucket, so inspect real deployed behavior under load. The app does not blindly trust browser-supplied forwarded IPs. These limits are not a global DDoS or spend cap.

All required persistence is awaited before a successful response. Runtime files are read-only application rules; no permanent writable filesystem, scheduled background cleanup process, or surviving post-response worker is required. Native shutdown time is limited, so shutdown cleanup is not used to commit important data. Future cloud inference must be revalidated against platform deadlines and cost limits before activation.

## 5. Frontend API configuration and rewrites

In the **frontend** project's Production environment set only these public build-time variables:

```dotenv
VITE_API_URL=/api
VITE_APP_NAME=ScamShield AI
```

Never put MongoDB credentials, JWT secrets, VirusTotal keys or AWS credentials in `VITE_*`. Production always uses `/api` and ignores both `VITE_API_URL` and the legacy local `VITE_API_BASE_URL`. Development supports either `VITE_API_URL=http://localhost:8000/api` or the existing local `VITE_API_BASE_URL=http://localhost:8000`; the private local file is preserved. A stale absolute production `VITE_API_URL` produces an informational warning without affecting the build or browser API origin. Existing service `/api/...` paths are normalized once, so requests do not become `/api/api/...`.

If the build reports **Production VITE_API_URL must be /api**, that deployment is using the older source. Deploy the latest `main` commit: the corrected build always uses `/api` and accepts an existing absolute API environment setting. You may set the **frontend** project's Production `VITE_API_URL` to `/api` for clarity. The committed API rewrite contains the actual backend address. Environment changes do not update existing deployments. [Vercel environment variable management](https://vercel.com/docs/environment-variables/managing-environment-variables).

After the backend's actual domain is assigned, configure the rewrite **locally, before committing/deploying the frontend**, from `frontend/`:

```powershell
$backendOrigin = Read-Host 'Paste the actual backend HTTPS origin from Vercel'
npm run configure:vercel -- $backendOrigin
git diff -- vercel.json
```

The script accepts an HTTPS origin only and updates the first destination in `frontend/vercel.json` to that origin plus `/api/:path*`. Review, commit and upload this public configuration when authorized. Vercel reads routing configuration before building; changing it only inside a Build Command is too late.

The committed starting structure is:

```json
{
  "rewrites": [
    {"source": "/api/:path*", "destination": "https://BACKEND_PROJECT_URL/api/:path*"},
    {"source": "/(.*)", "destination": "/index.html"}
  ]
}
```

The displayed `BACKEND_PROJECT_URL` is the template placeholder; the repository's current configuration already uses the supplied actual backend origin. The API rule comes first and preserves the prefix. React Router deep links fall back to `index.html`; unknown API paths must return backend JSON 404s. API caching is explicitly disabled, including for externally rewritten responses. Static security headers preserve local OCR worker/WASM support while restricting scripts, framing and other capabilities. [Vercel rewrites](https://vercel.com/docs/routing/rewrites).

Use Node 24, `npm ci --include=dev`, `npm run build:vercel`, and `dist`. `prebuild` copies the locally served English/Kannada OCR assets. Do not upload virtual environments, `node_modules`, local test output, or raw screenshots. A normal `npm run build` can validate source before URLs are assigned; the deployment-specific command intentionally rejects an unresolved backend placeholder.

## 6. Cookies, CORS, CSRF and private reports

The browser calls its frontend origin. Forwarded login responses set host-only cookies with no `Domain` attribute, so cookies belong to that frontend domain rather than the backend host. Access and refresh cookies are Secure/HttpOnly, `SameSite=Lax`, `Path=/`; the signed CSRF cookie is intentionally readable and travels with the matching header. Axios keeps credentials enabled and retries CSRF/session refresh once. Logout/revocation and expiry use the database.

`FRONTEND_URL` must exactly match the deployed browser origin. CORS permits that one origin with credentials; it never uses `*`. Trusted hosts are explicit and production rejects wildcard host entries. Do not solve 400/403 errors by disabling trusted hosts, CSRF, JWT checks, report ownership, or secure cookies. Use separate environment values for a preview domain instead of allowing every `*.vercel.app` tenant.

Original images remain in the browser for OCR. Reviewed text is masked again by the backend. With both optional external services disabled, scans run locally on the backend and report actual mode/consent use. The existing optional Bedrock/Nova/Strands source and separate AI requirements are retained. Enabling cloud later requires a separate dependency, IAM, logging, privacy, timeout and billing review; installing only the core requirements is intentional for this demonstration.

## 7. Local verification and repeatable production-bundle smoke test

Core runtime packages remain pinned, including FastAPI `0.165.1`, Starlette `1.10.0` and OpenTelemetry API `1.45.3`; the previous `get_logger` compatibility fix is preserved. Native deployment installs the explicit `[project].dependencies` from `pyproject.toml`, with `uv.lock` fixing the transitive resolution. The same 13 direct pins remain in `requirements.txt` for existing local/Docker commands; the build check rejects drift between the manifests. Pandas, scikit-learn, Matplotlib and optional AI SDKs are excluded from the native core environment. Linux CPython 3.14 wheels were resolved/downloaded from PyPI; a hosted Vercel Linux invocation still needs verification after redeployment.

From the repository root, basic checks:

```powershell
.\backend\venv\Scripts\python.exe -m pip check
.\backend\venv\Scripts\python.exe -m ruff check --config backend/pyproject.toml backend evaluation
.\backend\venv\Scripts\python.exe backend\scripts\check_repository.py
```

Set `TEST_MONGODB_URI` privately in your shell to a **test** replica set/Atlas identity authorized for disposable `sst_...` databases, then run `python -m pytest -q backend/tests` from the root using the existing environment. Without it, integration tests explicitly skip. The suite never falls back to a fake production database. AWS transport is stubbed/blocked in automated tests.

In `frontend/`, run `npm test`, `npm run test:api`, `npm run test:browser`, and `npm run build`. To exercise the built production frontend against actual local HTTP/Atlas without deploying, start the isolated test backend in a separate terminal:

```powershell
.\backend\venv\Scripts\python.exe backend\scripts\serve_vercel_verification.py
```

It binds only `127.0.0.1:8001`, creates a unique disposable database, forces AWS/reputation off, leaves the original database and `.env` untouched, and removes its generated database when stopped normally. The configured database identity must be allowed to create/drop this test database. Stop the helper with Ctrl+C after verification.

From `frontend/` after building:

```powershell
$env:LIVE_API_BASE_URL='http://localhost:8001'
$env:LIVE_FRONTEND_URL='http://localhost:5177'
$env:LIVE_REPORT_STORAGE='true'
$env:LIVE_PRODUCTION_FRONTEND='true'
npm run test:live
```

Playwright starts a **loopback-only test proxy** serving `dist`. It verifies relative API requests, API JSON vs SPA fallback, deep-link refresh, real authentication, inline storage consent/cancel, save/reload, profile changes, actual dashboard counts, cloud opt-out, safe URL analysis, real local screenshot OCR, Kannada, and deletion. Separate production ASGI tests exercise HTTPS/Secure/HttpOnly/host-only cookies, CSRF/origin checks, and shared sessions/receipts/rate limits across two app instances. This local proxy is not Vercel's routing infrastructure; public hosting, platform headers and production TLS/cookies must still be checked on the deployed domains.

## 8. Deploy, redeploy and test the public site

After an authorized upload and project/environment configuration, deploy the backend first. Verify the actual backend `/`, `/api/health`, `/api/ready` return JSON 200. `/docs` and `/openapi.json` are intentionally disabled in production. Readiness failure is not a successful release.

Configure and commit the frontend rewrite with the actual backend origin, set its public environment variables, then deploy the frontend. Redeploy the affected project after changing environment variables; frontend variables are baked in at build time. Updating a domain may require changes to the backend origin/host settings as well as the frontend rewrite. Keep application JWT/database configuration stable across a routine redeploy.

On the **actual frontend domain** verify:

1. `/api/health` and `/api/ready` return JSON; `/api/nonexistent-route` returns JSON 404, not the SPA. Refresh `/app/history` and `/login` without a Vercel 404.
2. Register/log in with synthetic data. Inspect cookie attributes and the forwarded Set-Cookie headers; reload, refresh the session and log out.
3. Scan a synthetic OTP/urgent bank message, a benign message, an approved public URL, and locally extracted screenshot text. Check masking, mode labels, English/Kannada review and risk explanations.
4. Save with explicit consent, reload and verify saved-only counts/history. Try another account's report URL and confirm no access. Delete the test reports/account.
5. Verify off-origin/CSRF failures, rate-limit 429 behavior, security headers, and that private responses are not cached. Review Vercel/Atlas diagnostics without logging submitted content or secrets.

Keep the deployed backend reachable by the frontend rewrite. Vercel Deployment Protection pages are HTML, not application API JSON; resolve that project-level access configuration without weakening the application's JWT/CSRF/ownership controls.

## 9. Common deployment errors

| Symptom | Check and resolution |
| --- | --- |
| Framework/entrypoint not found | Root is `backend`; Python 3.14; `[tool.vercel].entrypoint="main:app"`; existing `main.py` export; no old builders/routes overrides |
| `ModuleNotFoundError: httpx` or another core package | Deploy the commit with `[project].dependencies` and `uv.lock`; root `backend`; automatic Python install; repository Build Command `python scripts/check_runtime_dependencies.py`; redeploy with the old build cache disabled |
| Function import/`get_logger` error | Use the committed core pins together; clear stale build cache after correcting dependencies; do not patch installed packages or upgrade telemetry independently |
| Startup/readiness fails | Privately verify URI/password/authSource, Atlas egress access, replica set, index permissions and limits. Preserve TLS certificate verification |
| `Invalid host header` / HTTP 400 | Deploy the latest source, enable Vercel system environment variables, and check that the production domain points to that deployment. Additional domains need exact JSON `ALLOWED_HOSTS`; redeploy after environment changes |
| Login or CSRF HTTP 403 | Exact HTTPS `FRONTEND_URL`, Secure host-only cookies, original `/api` forwarding, credentials and fresh CSRF token; empty `ORIGIN_VERIFY_SECRET` unless a real proxy supplies it |
| `/api/api/...`, 404 or HTML API response | `VITE_API_URL=/api`; first rewrite preserves exactly one `/api`; backend uses `/api` routes; check Deployment Protection and placeholder guard |
| React refresh 404 | Keep the SPA catch-all after the API rule; Vite output is `dist` |
| Saving fails or history stays empty | Operator storage true, explicit account/report opt-in, a new issued scan within the 15-minute receipt lifetime, consistent JWT/database across instances; unsaved tab results do not change statistics |
| OCR assets fail | `npm ci --include=dev`; allow `prebuild` to copy OCR data; verify `/ocr/` files and worker/WASM loading on the actual domain |
| Auth 429 behind a proxy | Buckets can combine proxy/NAT clients; wait/review legitimate traffic and bounded settings. Do not trust arbitrary forwarded-IP headers to evade limits |
| Function size/time/connection failures | Keep core requirements only, exclusions intact, a small per-instance pool and regional latency low; inspect Atlas/Vercel quotas before increasing limits |

## 10. Limits and remaining manual release work

The backend origin has been supplied and configured for API forwarding. The operator still controls Vercel settings, private variables, Atlas egress authorization, backend/frontend redeployment and public-domain smoke checks. A local build/test is not proof of a successful hosted release.

Vercel's documented standard Python bundle ceiling is 500 MB; a separately enabled Large Functions beta exists, but this project does not need it. The function deadline is capped here at 60 seconds, with a 30-second application request bound. Plan-level compute, requests, transfer, build and account quotas still apply. Hobby is for eligible personal/noncommercial use, not guaranteed free unlimited production. Verify current terms in [function limits](https://vercel.com/docs/functions/limitations), [duration settings](https://vercel.com/docs/functions/configuring-functions/duration) and [Hobby plan](https://vercel.com/docs/plans/hobby).

Cold starts include Argon2 setup, MongoDB ping/index checks and network latency. Pool/concurrency limits are per instance, and horizontally scaled instances can exhaust database connections. The default authentication bucket may combine clients behind a proxy. Free dynamic egress may require the Atlas network tradeoff described above. Vercel shutdown cleanup has a short grace period; important writes must finish before responding. Raw/evaluation data and large research libraries stay outside the function. AWS and VirusTotal remain disabled and unverified live; no billable inference is required or performed.

## Files prepared

| Area | Created or modified files |
| --- | --- |
| Backend discovery/config | `backend/main.py`, `.python-version`, `vercel.json`, `.vercelignore`, `.env.vercel.example`, `.env.example`, `.gitignore`, `pyproject.toml` |
| Backend lifecycle/security | `backend/app/config/database.py`, `settings.py`; `backend/tests/test_vercel_deployment.py`, `test_configuration.py`; `backend/scripts/serve_vercel_verification.py` |
| Frontend routing/build | `frontend/vercel.json`, `.vercelignore`, `.env.example`, `.env.production.example`, `vite.config.js`, `package.json`, `package-lock.json` |
| Frontend API/configuration | `frontend/src/services/api.js`, `src/utils/apiConfig.js`, `src/main.jsx`; `scripts/vercel-config.mjs`, `configure-vercel.mjs`, `check-vercel-config.mjs` |
| Verification | `frontend/tests/api-config.test.js`, `tests/browser/live.spec.js`, `playwright.live.config.js`, `scripts/serve-production-test.mjs` |
| Repository/docs | `.gitignore`, `.github/workflows/ci.yml`, `README.md`, `frontend/README.md`, `backend/README.md`, this guide and the verification record |
