# Cloudflare and production deployment

Deploy the API behind HTTPS with a private origin. [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/) establishes outbound connections and can keep the API off the public Internet. A tunnel protects the origin path only when public listeners/firewall bypasses are closed. An alternative public origin needs firewall restrictions and authenticated TLS connections appropriate to that deployment.

1. Provision Atlas with a dedicated application account, TLS, narrowly restricted network access, and a replica set supporting transactions. Load credentials through your deployment's secret manager.
2. Set `APP_ENV=production`, `COOKIE_SECURE=true`, `COOKIE_SAMESITE=lax`, an HTTPS `FRONTEND_URL`, and explicit `ALLOWED_HOSTS`. Generate a strong JWT secret outside Git. Keep frontend and API on the same site, preferably the same origin; use `SameSite=none` only when a cross-site deployment requires it and browsers permit third-party cookies.
3. Run the API on loopback or a private service network. Expose only the trusted reverse proxy or tunnel connector. Production disables public Swagger/OpenAPI. Do not expose MongoDB ports.
4. Configure Cloudflare DNS/tunnel routes and HTTPS for the application hostname. Route `/api/*` to the API and static frontend paths to the web server. Apply available managed WAF, bot protection, and edge authentication/scan rate rules. Verify actual plan availability and pricing rather than assuming all protections or AWS inference are free.
5. Disable caching for `/api/*`; responses also contain `Cache-Control: no-store`. Redact cookie, authorization, body, query, and response data from proxy/edge logs. Never cache `Set-Cookie` responses.
6. Leave backend authentication, CSRF, strict validation, and shared MongoDB rate limits enabled. Configure body-size and timeout limits at the edge consistent with the backend's 64 KiB/30-second defaults. Monitor aggregated errors and provider cost without logging content.

The provided container starts Uvicorn with `--no-proxy-headers`. It ignores client-supplied `X-Forwarded-For`, `X-Forwarded-Proto`, and `CF-Connecting-IP`. Application code reads only the socket peer IP. If all traffic passes through one proxy, authentication IP limits are conservatively shared by that proxy's users until trusted client-IP forwarding is configured.

To enable real client IPs, configure a trusted reverse proxy to strip untrusted forwarding headers and create its own verified chain. Then set Uvicorn `--proxy-headers --forwarded-allow-ips=<exact proxy addresses or networks>` for that private deployment. Never use `*` on a reachable origin. Do not read `CF-Connecting-IP` directly from arbitrary Internet clients. Verify behavior with spoofed headers and attempts to bypass Cloudflare. The optional `ORIGIN_VERIFY_SECRET` gates the API using `X-Origin-Verify` inserted by a trusted private proxy; never embed this header or secret in browser code. Configure health probes through the same boundary when the gate is enabled.

Cloudflare features are infrastructure configuration, not Python security functions. No Cloudflare account or deployment was created by this implementation. Before release, verify TLS/cookies/CORS/CSRF in a browser on the real hostname, multiple-worker rate limits, database failover, backups/restores, retention, origin isolation, and provider billing alerts.

## Prepared implementation and plan baseline

The repository now includes [production Compose/Nginx configuration](deployment.md), a private origin-secret header, same-origin API routing, restricted container users, CSP/security headers, no-store API responses and readiness probes that supply the origin header privately. Docker is absent locally, so this is prepared source configuration rather than a tested hosted deployment. The operator has not selected or connected a Cloudflare plan; the following is a **Free-plan preparation baseline**, not a claim that paid features were enabled.

| Protection | Free baseline | Paid options / verification |
| --- | --- | --- |
| WAF | Cloudflare Free Managed Ruleset, a subset | Full Cloudflare Managed/OWASP rulesets require the relevant paid plan; see [managed-rule availability](https://developers.cloudflare.com/waf/managed-rules/) |
| Bots | Bot Fight Mode | Super Bot Fight Mode is available on Pro/Business; granular Bot Management is an Enterprise product. Free Bot Fight Mode has limited exception control; verify legitimate API/OCR flows. See [bot products](https://developers.cloudflare.com/bots/) |
| Edge rate limiting | One rate-limiting rule | Current documented quotas: Pro 2, Business 5; advanced characteristics/actions depend on entitlement. Prioritize scan cost protection and retain backend login/per-user limits. See [rate-limiting availability](https://developers.cloudflare.com/waf/rate-limiting-rules/) |
| HTTPS | Configure certificates and encryption for the selected origin route | Full (strict) validates a public origin certificate. [Encryption modes](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/) and [Tunnel HTTPS origin guidance](https://developers.cloudflare.com/tunnel/troubleshooting/https-origins/) explain the different paths |
| DDoS/origin protection | Use proxied DNS/Tunnel and available network protections | A DNS-only or directly reachable origin can bypass these controls; verify firewalls, exposed ports and origin authentication |

Review actual account entitlements and current limits before release. Do not configure unsupported paid features automatically. No DNS changes, WAF rules, tunnel, certificate or paid plan were created here. Production security testing must include legitimate suspicious text that could trigger WAF false positives; review narrow rule exceptions rather than bypassing application authentication or validation.
