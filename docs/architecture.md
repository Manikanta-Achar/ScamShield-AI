# Security architecture

The browser performs local OCR and initial masking. Authenticated JSON requests pass exact-origin CORS, allowed-host checks, signed session-bound CSRF, request-size/deadline/concurrency controls, strict Pydantic schemas, and database-backed rate limits. Routes delegate to services and owner-scoped repositories; MongoDB Atlas is the persistent store. [PyMongo's asynchronous API](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/reference/migration/) is used directly, without Motor or an in-memory database fallback.

```mermaid
flowchart LR
  Browser[Browser: local OCR and masking] --> Guards[Cookie authentication, CSRF, validation, limits]
  Guards --> Mask[Secondary backend masking]
  Mask --> Rules[Grounded English and Kannada rules]
  Mask -. Optional bounded per-scan Agent .-> AI[Bedrock Nova / Strands]
  Rules --> Report[Validated report and signed save receipt]
  AI --> Report
  Report --> Browser
  Browser -->|Explicit storage consent| Save[Receipt verification and owner check]
  Save --> Mongo[MongoDB: summaries by default]
```

Authentication uses Argon2id password hashes, narrowly scoped JWT access cookies, opaque random refresh cookies stored only as keyed hashes, absolute session expiration, atomic rotation, replay revocation, and per-request session/user validation. CSRF follows the [OWASP signed double-submit pattern](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html); tokens are bound to refresh-session identity. Origin checks and JSON-only write requests provide additional protection.

Report ownership is part of each database query. IDs are UUIDs, strings are bounded, emails are normalized, client operators are forbidden by schemas, and search is escaped. Atlas transactions serialize save/account-deletion writes against the user record. A unique normalized-email index prevents duplicate-registration races. TTL indexes support retention; query filters hide expired data before asynchronous deletion finishes.

Unsaved report content is returned only to the requesting browser. Short-lived receipts retain an HMAC digest, user ID, expiration, and consumption flag. Saves verify a signed digest covering the actual report fields rather than trusting arbitrary frontend findings. Summary-only retention is default; explicit `retain_content` is required to keep sanitized text. Account deletion removes user, reports, receipts, and sessions in one transaction.

The URL parser accepts public HTTP(S) syntax and rejects private/link-local/loopback/metadata addresses, userinfo, dangerous schemes, alternate numeric hosts, local suffixes, backslashes, and unusual ports. It does not resolve or fetch submitted targets. Thus parsing a hostname that later resolves privately cannot cause an outbound request. Only the fixed VirusTotal domain endpoint is available, with exact operator-approved public domains; all other reputation remains unverified. Domain lookups can become public indicators, so operator approval is required in addition to user analysis consent.

AI input is sanitized evidence in a distinct data message; trusted instructions stay separate. The actual Strands SDK creates one isolated Agent per scan with five restricted tools: phishing patterns, validated domains, permitted reputation, configured organisation matches and curated guidance. Hooks, transport guards, token accounting, deadlines and bounded worker concurrency enforce real limits. There are no shell, filesystem, arbitrary HTTP or database tools. Injection matches are advisory evidence, not a complete defense. Strict Pydantic output validation rejects extra fields, unsupported claims, ungrounded phrases and recognizable secrets; backend weights determine risk. SDK tracing/session storage and sensitive logging are disabled. Disabled AWS requires no clients or credentials. Live access, provider retention and model quality require operator verification; see the [AWS guide](aws_integration.md).

Logging emits only allowlisted event/status/route-template/request-ID/timing/error-class fields. It excludes messages, URLs, query strings, user identities, cookie values, provider exception text, and bodies. Run Uvicorn without access logging to avoid URL/query leakage. The runtime disables HTTP client/driver diagnostic logging. TLS, Atlas encryption/backup policy, secret rotation, deployment origin restrictions, and infrastructure telemetry are operator responsibilities.
