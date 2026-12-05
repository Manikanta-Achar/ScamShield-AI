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
