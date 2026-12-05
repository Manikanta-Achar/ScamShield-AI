# Threat model

Protected assets are account credentials, message/screenshot contents, report ownership, saved sanitized summaries, session tokens, external API keys, and provider budgets. Untrusted actors include anonymous Internet clients, authenticated users attempting cross-account access, content senders embedding malicious instructions, third-party reputation data, and model output.

| Threat | Implemented control | Remaining consideration |
| --- | --- | --- |
| Credential stuffing | Argon2id; generic login errors; shared authentication buckets | Edge bot controls, verified email, recovery and MFA are future work |
| CSRF/session theft | HTTP-only cookies; signed session-bound token; Origin/JSON checks; expiration/replay revocation | XSS or a compromised browser can still act as the user |
| Cross-user access | Verified session owner included in all report queries | Audit any future admin/bulk endpoints |
| Fabricated saved reports | Owner-bound signed digest and consumed server receipt | Key compromise invalidates proof; rotate operationally |
| NoSQL injection | Strict schemas; literal escaped search; UUIDs; no client operators | New filters must preserve this boundary |
| SSRF | No submitted target DNS/HTTP operations; strict public-target parser | Future URL fetch tools would require separate SSRF controls |
| Sensitive data disclosure | Browser/backend masking; no body/query logs; summary-only consent storage | Pattern masking misses arbitrary or context-specific secrets |
| Prompt injection | Untrusted data separation; no privileged tools; strict grounded output | The future concrete agent needs adversarial testing |
| Abuse/cost escalation | Shared MongoDB buckets; deadlines; body/input bounds; concurrency and retry limits | Multi-instance concurrency totals and edge limits need deployment sizing |
| Orphaned account data | Transactional deletion and save serialization through the user record | Provider/operator backups need documented retention handling |
| Origin bypass | Allowed hosts; optional proxy secret; private-origin deployment instructions | Actual firewall/tunnel configuration is deployment work |

Rule scores describe heuristic indicators, not statistical risk probabilities. Approved-domain mappings are configurable hints and can age; they do not certify an organization or URL. Automated tests cover boundaries and known regressions, not a complete penetration test.
