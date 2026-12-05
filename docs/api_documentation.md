# Backend API reference

All bodies are JSON. Unknown fields, wrong types, unsupported languages, unbounded strings, and malformed IDs are rejected. Browser cookies carry access/refresh credentials; token values are never returned in JSON. Errors contain a safe `detail`, optional validation codes, and an `X-Request-ID` header, without echoing submitted bodies.

## Session lifecycle

1. `GET /api/auth/csrf` sets a signed readable `csrftoken` cookie and returns `{csrf_token}`.
2. Send that value as `X-CSRFToken` on every POST/PATCH/DELETE, including login/registration. A cookie is required too. Requests from a different `Origin` are rejected.
3. Login sets HTTP-only access and refresh cookies and returns a new session-bound `csrf_token` plus public `user`. Replace the in-memory CSRF value.
4. `POST /api/auth/refresh` rotates the refresh token and CSRF nonce. The expiration is absolute, not indefinitely extended. Replay of a consumed refresh token revokes its session, including existing access tokens.
5. Logout revokes the session in MongoDB and clears cookies. Expired access cookies can be refreshed before logout.

Access JWT validation pins HS256, issuer, audience, purpose, subject, issued/expiry dates, and session revocation. Each protected request loads the verified owner from MongoDB. Registration does not automatically sign in. Passwords require 12–128 characters with upper/lowercase letters, a digit, and a symbol. Login errors are generic. Duplicate registration returns a generic 409.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/` | Application and API version |
| GET | `/api/health` | Liveness; no dependency secrets |
| GET | `/api/ready` | MongoDB readiness; 503 when unavailable |
| GET | `/api/auth/csrf` | CSRF bootstrap |
| POST | `/api/auth/register` | `{name,email,password}` → public user; 201 |
| POST | `/api/auth/login` | `{email,password}` → user and CSRF token; cookies |
| POST | `/api/auth/refresh` | `{}` → rotated cookies and CSRF token |
| POST | `/api/auth/logout` | Revoke current session |
| GET | `/api/auth/me` | Current public user |
| POST | `/api/scan/text` | `{text,language,consent}` |
| POST | `/api/scan/url` | `{url,language,consent}`; HTTP(S) URL or bare public domain |
| POST | `/api/scan/screenshot` | `{text,language,consent,ocr_confidence?}`; JSON text only |
| POST | `/api/reports` | Explicitly consented, issued report save; 201 |
| GET | `/api/reports` | Paginated owner history |
| GET | `/api/reports/{report_id}` | Owner-scoped report; 404 for absent/other owner |
| DELETE | `/api/reports/{report_id}` | Delete one owned report |
| DELETE | `/api/reports` | Clear own history and consume pending receipts |
| GET | `/api/dashboard/stats` | Total/high/medium/low/unknown saved counts |
| GET | `/api/dashboard/recent-scans` | `limit=1..20`, default 5 |
| GET | `/api/dashboard/risk-distribution` | Four risk counts |
| GET | `/api/dashboard/scam-categories` | Actual category counts, top 100 |
| GET | `/api/dashboard/scan-activity` | `days=1..90`, default 7; UTC daily counts |
| GET | `/api/user/profile` | Public profile |
| PATCH | `/api/user/profile` | `{name?,preferred_language?}` |
| GET | `/api/user/privacy` | Storage preference, operator availability, retention |
| PATCH | `/api/user/privacy` | `{report_storage_enabled:boolean}` |
| DELETE | `/api/user/account` | Require `X-Confirm-Account-Deletion: DELETE` and login within 10 minutes |

All scan/report/dashboard/profile/privacy endpoints require authentication. Explanation languages: `en`, `kn`. Cloud processing requires `consent:true`; when consent is false and local fallback is enabled, the API performs only local analysis and returns `ai_status="CONSENT_DENIED"`. Otherwise denied consent returns 403. The default engine is local rule analysis. Input length is 10–10,000 for text/OCR and at most 2,048 for URLs. OCR confidence, if supplied, must be 0–100. Images/multipart bodies receive 415; image/base64 fields in JSON receive 422.

`analysis_mode` remains `RULE_BASED` or `AI`. `ai_status` is `DISABLED`, `COMPLETED`, `UNAVAILABLE`, or `CONSENT_DENIED`. Added optional/defaulted fields include `uncertainty_warnings`, usage counters and evidence `source` (`RULE_BASED`/`AI`). The requested `language` remains separate from heuristic `detected_language` (`en`, `kn`, `mixed`, `kn-Latn`, `unknown`). Scores are computed by backend weights, never accepted from the model. `/api/health` exposes safe capability status and reports live Bedrock access only after an actual successful transport/validated scan in that process. AI 503 errors carry `X-Analysis-Status: UNAVAILABLE` when local fallback is disabled. The current installation has no live AWS verification.

## Scan result and storage proof

A result includes `id`/`scan_id`, `input_type`, frontend-compatible lowercase `type`, language, `analysis_mode`, classification, risk level and optional heuristic score, category, summary, `sanitized_text`, actual matching `warning_signs`, URL findings, curated recommendations, truthful privacy flags, and server timestamp. `UNKNOWN` has no numeric score. Evidence phrases are checked against sanitized text. `detected_language` currently mirrors the selected output language for compatibility; automatic language identification is not implemented.

When storage is enabled by the operator, `save_token` is a short-lived signed receipt binding owner, scan ID, report digest, and server privacy metadata. MongoDB stores only its keyed digest and consumption state before save. No unsaved message, screenshot, or report body is persisted.

To save, send `scan_id`, `save_token`, `sanitized_text`, `risk_level`, optional `risk_score`, `category`, `summary`, `warning_signs` (`label,phrase,explanation,source`), `url_analysis` (`domain,reputation_status,indicators`), `recommendations`, `language`, lowercase `type`, `created_at`, and `consent:true`. All content must match the issued report; preserve evidence source when present (omitted source defaults to `RULE_BASED`). Client privacy flags are ignored. The frontend adapter preserves these fields. Trusted mode/language/AI status/uncertainty/usage come from the signed receipt. `retain_content` defaults to false; enabling it explicitly retains only sanitized text. Summary-only saves remove message content and evidence phrases. A consumed receipt cannot recreate a deleted report.

`GET /api/reports` accepts `page=1..1000`, `page_size=1..100`, uppercase `risk_level`, exact `category`, ISO timezone-aware `date_from`/`date_to`, and literal `search` up to 100 characters. It returns `{reports,total,page,page_size,has_more}`. Search metacharacters are escaped. Every query includes the verified owner's ID and active retention window. Empty history/dashboard results are valid zero/empty values.

Common errors: 401 invalid/expired session; 403 CSRF/origin/consent/disabled storage; 404 missing/unowned report; 409 duplicate registration or consumed receipt; 413 excessive body; 415 unsupported content type; 422 invalid schema; 429 shared rate limit with `Retry-After`; 503 unavailable engine/database; 504 request deadline.
