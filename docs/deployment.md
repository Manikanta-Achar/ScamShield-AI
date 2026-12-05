# Deployment preparation and release gates

No public service, DNS entry, AWS role or paid infrastructure was created. Docker is not installed on the development machine. Compose YAML syntax and source configuration were checked; container builds/runtime and hosted CI remain unverified. The application is a tested local prototype with weak measured rule detection, not an audited production fraud decision service.

## Prepared layout

`frontend/Dockerfile` builds the real Vite app/OCR assets and serves them with unprivileged Nginx on port 8080. The public API base is `/`, so cookies and API requests share the application's HTTPS origin. `backend/Dockerfile` optionally installs the pinned AI requirements, runs as UID 10001 and defaults to one Uvicorn worker with forwarding headers disabled.

`compose.production.yml` publishes only `127.0.0.1:8080`. The backend has no host port; Atlas is external and no MongoDB port is exposed. Containers drop capabilities, use read-only filesystems and bounded temporary mounts. Runtime settings come from a separate ignored production environment. Source `.env` files, dependencies and test artifacts are excluded from images. The ordinary `docker-compose.yml` remains a development-only replica set setup.

Nginx overwrites `X-Origin-Verify` using its private runtime environment and strips client forwarding headers. The secret never enters Vite build arguments or static browser files. Security headers/CSP are explicitly included in locations because Nginx `add_header` inheritance otherwise changes when location-specific cache headers are added. API caching and request-body access logs are disabled. The backend still enforces authentication, CSRF, input validation and MongoDB rate limits.

## Operator configuration

1. Install Docker on an approved machine/host. Build and smoke-test both images before any public release. Pin base-image digests for the reviewed release and scan the resulting images; floating `stable`/language tags are not an immutable release lock.
2. Create an ignored `.env.production` from `.env.production.example` only if absent. Do not overwrite `backend/.env`. Configure an application-scoped Atlas account, restricted network access, TLS, backups and restore/erasure policy. Prefer a deployment secret manager to plaintext environment files on hosted infrastructure.
3. Generate independent random `JWT_SECRET` and `ORIGIN_VERIFY_SECRET` outside source control, using URL-safe values. The proxy secret must be safe for a quoted HTTP-header value and must match in Nginx and FastAPI. Never place either secret in browser code, a build argument or a public repository.
4. Set the actual HTTPS `FRONTEND_URL` and explicit JSON `ALLOWED_HOSTS`, including the application's host and the loopback health-probe host. Production requires Secure cookies; same-site deployment uses `COOKIE_SAMESITE=lax`. Production refuses disabled MongoDB TLS, `ssl=false`, insecure certificate options and standard MongoDB URIs without explicit TLS. SRV uses TLS by default. Swagger/OpenAPI are disabled in production.
5. Keep AWS disabled until temporary/role credentials, the least-privilege [inference policy](../infrastructure/aws/iam-policy.json), model access/quotas, source/destination regions, privacy/logging and cost approval are verified. Production leaves `AWS_PROFILE` blank and uses the deployment service's restricted execution role/provider chain. Plain Docker Compose does not provision or attach a role automatically.
6. Enable optional report storage only if wanted, then require each user's storage preference and save consent. Keep VirusTotal off until a server-only key and exact public-domain allowlist have been reviewed.

Prepared commands from the repository root, after supplying the configuration:

```powershell
docker compose --env-file .env.production -f compose.production.yml config --quiet
docker compose --env-file .env.production -f compose.production.yml build
docker compose --env-file .env.production -f compose.production.yml up -d
```

These commands were not run here. They create local containers when the operator runs them; they do not configure Cloudflare, AWS hosting or DNS. The Compose interpolation requires nonblank secrets rather than silently using placeholders. Avoid printing resolved Compose configuration because it can contain secrets.

The container readiness probe sends the private origin header from its own environment and never prints it. Probe failures return nonzero without exception bodies. This avoids a deadlock where the proxy waits for a backend whose health request was rejected by the origin gate.

## HTTPS and Cloudflare

Keep the prepared HTTP origin private behind Cloudflare Tunnel or a trusted TLS terminator. It is not a public plaintext listener. A public HTTPS origin additionally needs a valid matching certificate, firewall restrictions/appropriate authenticated origin protection, and Full (strict) TLS. Tunnel transport and local-service certificate validation differ from public-origin Full (strict); configure them according to the chosen route. See the [Cloudflare plan/configuration guide](cloudflare_deployment.md).

The default backend ignores untrusted forwarding headers. If one proxy shares the socket IP, authentication IP limits are conservatively shared. For verified real-client IPs, configure an exact trusted proxy chain, strip incoming spoofed headers and scope Uvicorn's forwarded allowlist to that private chain. Never trust arbitrary `CF-Connecting-IP` or use a wildcard forwarded allowlist on a reachable origin.

## Production checklist

- [ ] Container builds, health checks, read-only mounts, OCR/WASM CSP and SPA/API routing tested on the target runtime.
- [ ] Public hostname, HTTPS, certificate rotation, Full (strict) or Tunnel settings and origin isolation verified; direct-origin bypass attempts rejected.
- [ ] CORS/Host/CSRF, Secure HTTP-only cookies, refresh rotation and logout tested in a browser on the actual hostname.
- [ ] Proxy origin secret is injected privately; missing/spoofed headers fail; no secret is present in static files or logs.
- [ ] Atlas account restricted to the application database; TLS verification, replica-set transactions, backups/restores, retention and deletion verified.
- [ ] IAM effective permissions, model/profile/destinations, quotas, logging/retention, AWS Budgets and billing alerts reviewed before live inference.
- [ ] WAF/bot/rate controls match the actual Cloudflare plan; false positives reviewed without disabling backend controls.
- [ ] Aggregate monitoring avoids bodies/tokens/credentials; runtime/container/dependency audits and rollback procedure verified.
- [ ] Multiple-instance request/AI capacity and cost reviewed. AI concurrency is per process; shared MongoDB rate limits do not create a global worker/token budget.
- [ ] Detection quality meets the intended use on fresh independent data. Current [measured baseline](model_performance_report.md) does not support autonomous safety decisions or a 95% claim.
- [ ] Account recovery, email verification and MFA decisions made for the release; those flows are not implemented here.
- [ ] Operator explicitly approves public deployment/DNS/paid infrastructure and any billable inference. Current approval is read-only AWS checks only.

AWS/Atlas/hosting/Cloudflare plans, inference and logging can incur charges. Budget alerts do not guarantee an immediate spending cutoff. No claim of a free deployment, formal penetration test or security certification is made.
