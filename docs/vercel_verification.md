# Vercel preparation verification

Verified locally on 5 December 2026, Windows / Python 3.14.5 / Node 24. The application is prepared for two Vercel projects; no public Vercel deployment was performed. No AWS credentials, billable inference or paid infrastructure were used. Existing local credentials were preserved.

| Check | Observed result |
| --- | --- |
| Core dependency compatibility | `pip check`: no broken requirements. Existing runtime pins retained, including FastAPI/Starlette/OpenTelemetry compatibility |
| Linux dependency resolution | All core requirements and dependencies resolved as CPython 3.14-compatible Linux/universal wheels from PyPI; combined uncompressed wheel content about **17.59 MiB**, excluding Vercel's runtime/source overhead |
| Minimal core import | Native `main:app` import succeeded with Boto3, Botocore, Strands, Pandas, scikit-learn and Matplotlib imports deliberately blocked; no cloud agent constructed |
| Python source checks | Ruff passes from the repository root, matching CI |
| Backend tests | **165 passed** in 126.40 seconds, using real disposable Atlas databases for integration; external model/reputation transport mocked or blocked |
| Native entrypoint | Re-exports the exact existing FastAPI app; no duplicate app |
| Serverless instance boundary | Two production-configured app instances shared sessions, refreshed cookies, save receipts, reports, logout revocation and persistent rate buckets |
| Production security | HTTPS ASGI tests verified Secure/HttpOnly/host-only cookies, `SameSite=Lax`, `Path=/`, origin rejection, no-store headers and disabled production Swagger |
| Configuration files | Both `vercel.json` files validated against applicable properties of the current official Vercel schema |
| Backend environment template | Covers **all 47** Settings fields; secrets blank; AWS disabled; explicit host/origin placeholders |
| Frontend unit checks | **11 passed**, including API normalization, prefix idempotence, placeholder validation, masking, inputs and EN/KN key compatibility |
| Existing browser regressions | **6 passed**: desktop/mobile navigation, demo, language, preferences, charts, reports and real browser OCR |
| API boundary browser checks | **7 passed**: masking, consent/cancellation, storage-disabled states, canonical saves, profile, metadata, OCR confidence and cloud opt-out |
| Production frontend build | `npm run build`: passed, 2,763 modules transformed; local English/Kannada OCR assets included |
| Production API references | Generated application JS contains no localhost/127.0.0.1 API endpoint or duplicated `/api/api/` path |
| Built frontend + real HTTP/Atlas | **3 passed** using static `dist` and a loopback API proxy: SPA deep-link/JSON separation, explicit save/cancel/reload/privacy, full registration/profile/scanner/OCR/Kannada/dashboard/deletion flow |
| Frontend security headers | **2 targeted production browser checks passed** after enabling the configured CSP/headers in the local proxy, including real local OCR under `worker-src 'self' blob:` and restricted scripts |
| Deployment placeholder guard | Intentionally rejects the unresolved backend host with an actionable setup message; no fake endpoint treated as working |
| Credentials/artifacts | Source scanner found no matched credentials or oversized source files; private environments, wheels, logs, datasets and test output are ignored |

The real HTTP smoke backend forced Bedrock and reputation services off and used a unique `sst_...` database. Browser tests removed their synthetic accounts/reports; the helper removes its remaining verification database on normal shutdown. The operator's existing backend/frontend services were retained. No actual `.env` values were copied into docs or frontend output.

The local forwarding harness uses the configured static security headers, real FastAPI endpoints, normal cookies/CSRF, and real MongoDB transactions. It does **not** emulate Vercel's internal runtime, egress network, deployment protection, edge host rewriting, public TLS, billing or quotas. Linux wheels prove package availability/selection, not execution of a hosted Linux function. These require the actual two-project deployment and public smoke checks in the [deployment guide](vercel_deployment.md).

The pending setup is explicit: create the project records, collect assigned domains, enter private backend values and public frontend settings, authorize any GitHub upload, replace the backend rewrite placeholder before deployment, configure Atlas network access, deploy both projects, and verify the real public domains. The full [environment list and configuration steps](vercel_deployment.md) are prepared; no Vercel URLs currently exist for this project.

## Follow-up: native runtime dependency failure

The operator later supplied `https://scam-shield-ai-smoky.vercel.app` and runtime logs showing `ModuleNotFoundError: No module named 'httpx'` while importing `app.main`. Root, health and readiness all returned the platform's `FUNCTION_INVOCATION_FAILED` response. This occurred before application environment validation or MongoDB startup.

The fix adds all 13 existing direct runtime pins to `[project].dependencies`, creates a core-only `uv.lock`, and runs `scripts/check_runtime_dependencies.py` as the native backend Build Command. It rejects missing packages, wrong direct versions, manifest drift, or an incompatible telemetry call before shipping a function. The preflight script is included in the build upload; tooling remains excluded from the runtime function bundle. A dedicated Linux CI job now performs a fresh locked uv sync and imports the native entrypoint without optional SDKs.

Local verification used a separate fresh uv environment containing 27 installed core/transitive packages, with no Strands/Boto3/evaluation libraries. The actual native entrypoint imported with `httpx==0.29.0`. A disposable Atlas-backed HTTP server in that environment returned 200 for `/`, `/api/health` and `/api/ready`; real synthetic registration/login, a genuine local rule-based scan and account deletion succeeded. Two regressions cover an omitted `httpx` manifest entry and an unavailable HTTP-client import. The existing virtual environment and operator `.env` were preserved.

Frontend forwarding now uses the supplied actual backend origin. The corrected source still requires Vercel redeployment and public endpoint verification; local success does not establish that the old failing hosted function has been replaced.

## Follow-up: production host rejection

After the dependency fix, the public root, health and readiness URLs returned HTTP 400 `Invalid host header` rather than the import crash. The operator reported updating `ALLOWED_HOSTS` and redeploying, but read-only public checks still observed that rejection. The previous dependency-fix GitHub run passed all four jobs (backend, frontend, containers and native-runtime).

The backend now supplements the explicit allowlist with exact `VERCEL_PROJECT_PRODUCTION_URL` and `VERCEL_URL` hostnames when Vercel system variables identify a production or preview deployment. It does not trust forwarded/request headers, enable wildcard hosts, or recognize another Vercel project's hostname. Non-Vercel/local operation retains the configured host list. System variables must be enabled in the Vercel project; additional custom domains still use explicit configuration.

The targeted deployment/configuration suite passed **38 tests**, with two database integration tests deliberately excluded from this hostname-only check. Ten new cases cover assigned production/preview domains, all three public endpoints, rejection of unrelated hosts and spoofed forwarded-host headers, local behavior, and malformed platform metadata. Readiness in these hostname tests uses a stubbed database ping; they do not establish a live database connection. Public verification remains required after deployment.

## Follow-up: frontend production API environment

The operator supplied frontend build logs stopping at `Production VITE_API_URL must be /api`. The corrected production client now always uses the same-origin `/api` root, independent of both API environment variables. The preflight still validates the actual backend rewrite and SPA order; an absolute API environment setting now produces an informational warning without exposing its contents or stopping the build. Local development retains its existing configurable API origin.

Verification passed **12 frontend unit tests**, including a CLI regression with a stale API URL containing a test-only sensitive query value. The production build succeeded in **15.51 seconds** with `VITE_API_URL=https://scam-shield-ai-smoky.vercel.app/`, which previously failed. Built application JavaScript contained no copy of that absolute backend address. A Chrome check of the actual `dist` output observed same-origin `/api/auth/me`, `/api/auth/csrf`, `/api/auth/refresh`, and `/api/auth/login` requests, without duplicate API prefixes or JavaScript errors. That browser check used intercepted authentication responses and created no real account. The temporary preview server was stopped afterward.

The exact GitHub lint command also passed after correcting the entrypoint test's import ordering. The operator must deploy the new source; an older failed deployment keeps the previous check and behavior.

## Follow-up: deployed registration origin

The operator supplied `https://scam-shield-ai-mrj7.vercel.app/register`. Both direct backend and frontend-forwarded health/readiness checks returned 200, and the frontend received a CSRF token. However, preflight requests from that frontend origin returned 400 `Disallowed CORS origin`. A diagnostic registration POST containing an empty JSON object returned 403 `Origin is not allowed`; it contained no account details and could not create an account. The forwarded CSRF cookie lacked Secure. These checks establish an origin/configuration failure rather than a database outage.

The safe backend production template now includes both confirmed public domains. The deployment guide supplies the exact origin and production cookie settings. The frontend displays a specific, translated account-configuration message for this fixed backend error instead of calling it a connection outage. Local verification passed **12 unit tests**, **8 API browser tests** in 43.0 seconds (including a valid matching-password registration fixture), and the production build in 15.90 seconds. Browser API responses were intercepted; no live account was created.

The operator reported updating the backend environment, but the subsequent public checks still observed the origin rejection and insecure cookie. Correct production environment values and the deployment serving the stable backend alias still need confirmation. The source/template changes do not modify Vercel account settings.
