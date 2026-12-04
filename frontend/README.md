# ScamShield AI frontend

A complete React + Vite application with a dark/light cybersecurity interface, English and Kannada translations, and an explicitly selected, browser-only demo. The existing Python backend files were empty when development started and have been preserved.

## Run locally

Requires Node.js 20.19+ or 22.12+ (Node 24 was used for verification).

```powershell
cd frontend
npm install
npm run dev
```

Open the Local URL printed by Vite. Select **Scan a message** or **Explore demo** to enter the labelled demo without an account. Load a provided sample in the scanner to generate a predefined example report. The demo never classifies arbitrary personal content, authenticates a fake user, contacts an AI service, or silently replaces a failed API response.

```powershell
npm run build
npm run preview
npm test
npm run test:browser
npm run test:api
```

Browser tests use installed Google Chrome and start or reuse Vite on port 5173. API boundary tests start a separate Vite instance on port 5174 and intercept requests with test-only fixtures; they do not certify a live backend. Screenshots are written to `test-artifacts/`. Alternatively change the Playwright channel to an installed browser.

## Implemented routes

| Route | View |
| --- | --- |
| `/` | Landing page, 10 features, shield visual, example report, workflow |
| `/login`, `/register` | Validated authentication forms and explicit demo entry |
| `/app` | Dashboard with actual available report/session data, empty states, charts |
| `/app/scan`, `/app/scan/text` | Message scanner and predefined examples |
| `/app/scan/url` | URL validation and inert domain preview |
| `/app/scan/screenshot` | Browser-local OCR, image validation, editable extracted text |
| `/app/reports/:id` | Evidence, risk, URL intelligence, recommendations, export, consent saving |
| `/app/history` | Saved reports, filters, pagination, confirmed deletion |
| `/app/safety`, `/safety-guide` | Seven safety guides and official reporting resources |
| `/app/privacy`, `/privacy` | Masking/cloud explanation, consent preferences, retention policy |
| `/app/profile` | Authenticated profile or clearly identified demo profile |

`/app/*` requires either a backend-authenticated session or an explicitly selected demo. The demo identity is never treated as backend authentication. Unknown routes show a recovery page. Report state is isolated whenever the authenticated identity or demo mode changes.

## API integration

Copy `.env.example` to `.env.local` and set `VITE_API_BASE_URL` to the FastAPI origin, such as `http://localhost:8000`. Restart Vite after changes. This public value must never include secrets. No AWS APIs are called directly from the browser.

Services support the exact requested endpoint paths:

- `POST /api/auth/register`: `{ name, email, password }`
- `POST /api/auth/login`: `{ email, password }`
- `GET /api/auth/me`: user object `{ id, email, name }`, optionally nested under `user`
- `POST /api/auth/logout`
- `POST /api/scan/text`: `{ text, language, consent: true }`
- `POST /api/scan/url`: `{ url, language, consent: true }`
- `POST /api/scan/screenshot`: **JSON text only**, `{ text, language, consent: true }`; no image or multipart upload
- `POST /api/reports`: sanitized report fields, `scan_id`, and `consent: true`
- `GET /api/reports`: report array or `{ reports|items, total?, has_more? }`; supports `page` and `page_size=100`
- `GET /api/reports/:id`, `DELETE /api/reports/:id`
- `GET /api/user/profile`
- `DELETE /api/user/account`

Expected report response (the response can also be nested under `report`):

```json
{
  "id": "server-report-id",
  "risk_level": "high",
  "category": "Banking / KYC scam",
  "detected_language": "en",
  "summary": "A concise explanation based on the available evidence.",
  "sanitized_text": "Only reviewed text",
  "warning_signs": [
    { "label": "Artificial urgency", "phrase": "2 hours", "explanation": "A short deadline creates pressure." }
  ],
  "url_analysis": [
    { "domain": "example.com", "reputation_status": "unverified", "indicators": [] }
  ],
  "recommendations": ["Verify through the official app."],
  "type": "text",
  "created_at": "2026-12-04T12:00:00Z"
}
```

`risk_score` is optional and displayed only if it is a finite backend-provided number. No score is invented for demo examples. Missing or unsupported risk classifications become **Unknown**; absent URL intelligence stays unverified. Backend explanation/evidence is rendered as text, never HTML.

The backend must implement secure HTTP-only session cookies, cookie expiration, CORS with an explicit allowed frontend origin and credentials, CSRF protection, rate limits, validation, and authorization for every user-owned report/account operation. Axios uses `withCredentials`; its CSRF names are `csrftoken` and `X-CSRFToken` and should match the deployed backend. No token/credential persistence is implemented in localStorage. A bearer-token-only backend requires an agreed, in-memory session adapter; do not store passwords or bearer tokens in localStorage.

Authentication, real AI analyses, external threat intelligence, durable report storage, server authorization, account deletion, and deployed retention policy require the backend. No backend security behavior is claimed by the frontend. Backend schema files were empty; the JSON shapes above document the frontend's integration expectations and must be reconciled when the API is implemented.

## Privacy behavior

- OTPs, phone numbers, emails, Aadhaar patterns, account/card numbers, identifiable password labels, generic long numbers, URL query values, credentials, and fragments are masked locally on a best-effort basis.
- Users can inspect the original locally, edit the sanitized text, and consent before analysis. Editing resets consent. A second masking pass runs at confirmation and again at the scan service boundary.
- Original messages are discarded from scanner state when analysis starts. Originals and screenshots never enter scan/report request payloads. Object URLs are revoked; OCR workers are terminated after use.
- Tesseract.js runs in a browser worker. `predev` and `prebuild` copy its worker, two LSTM engine variants, and English/Kannada language data from installed packages into `public/ocr`. OCR assets load on demand from the same app origin, with no OCR CDN dependency. The screenshot itself is not uploaded. Google Fonts makes external asset requests; the interface has system and Kannada font fallbacks.
- Unsaved scans and demo reports exist only in tab memory and clear on refresh or session exit. Saving is never automatic and requires a separate consent dialog. Download exports sanitized content as plain text.
- Only theme, language, and cloud/storage preferences are persisted locally. Masking can miss details, including arbitrary secrets in prose or URL paths. Manual review is always required.
- Disabling cloud analysis blocks real scan submission. Disabling optional storage blocks saving new reports; neither switch deletes existing reports or revokes already submitted requests.
- Saved-report retention, account deletion semantics, database security, and cloud-processing policy are controlled by the backend operator and must be confirmed before production deployment.

Official Indian financial cyberfraud reporting guidance: [National Cybercrime Reporting Portal](https://cybercrime.gov.in/) and its [official reporting instructions (1930)](https://cybercrime.gov.in/UploadMedia/instructions_citizenreportingcyberfrauds.pdf).

## Files and dependencies

All pre-existing files under `src/` have been implemented. Added reusable modules are `components/UI.jsx`, `components/ShieldVisual.jsx`, `context/UIContext.jsx`, and `context/ReportContext.jsx`. Also configured `package.json`, `package-lock.json`, `vite.config.js`, `index.html`, `.env.example`, `.gitignore`, and `public/logo.svg`; added security and browser tests and this README. The backend and other project directories are unchanged.

Runtime: React, React DOM, React Router DOM, Tailwind CSS with its Vite plugin, Lucide React, Framer Motion, Recharts, Axios, Tesseract.js, i18next, and react-i18next. Development: Vite, React Vite plugin, Playwright, and the English/Kannada Tesseract language-data packages used to prepare static OCR assets. Production pages, charts, and OCR are split into lazy-loaded chunks. OCR assets add about 13 MB to the static build and are requested only for extraction. The OS reduced-motion preference is respected.

Complete modified/added source and configuration file list (relative to `frontend/`):

```text
.env.example
.gitignore
README.md
index.html
package.json
package-lock.json
vite.config.js
playwright.config.js
playwright.api.config.js
public/logo.svg
scripts/prepare-ocr.mjs
scripts/test-api.mjs
src/main.jsx
src/App.jsx
src/index.css
src/components/ConsentModal.jsx
src/components/EvidenceHighlight.jsx
src/components/Footer.jsx
src/components/LanguageSelector.jsx
src/components/Loading.jsx
src/components/Navbar.jsx
src/components/PrivacyPreview.jsx
src/components/ProtectedRoute.jsx
src/components/RiskIndicator.jsx
src/components/ScreenshotScanner.jsx
src/components/SecurityRecommendations.jsx
src/components/ShieldVisual.jsx
src/components/Sidebar.jsx
src/components/TextScanner.jsx
src/components/UI.jsx
src/components/URLScanner.jsx
src/context/AuthContext.jsx
src/context/LanguageContext.jsx
src/context/ReportContext.jsx
src/context/UIContext.jsx
src/locales/en.json
src/locales/kn.json
src/pages/Dashboard.jsx
src/pages/History.jsx
src/pages/Landing.jsx
src/pages/Login.jsx
src/pages/PrivacyPolicy.jsx
src/pages/Profile.jsx
src/pages/Register.jsx
src/pages/SafetyGuide.jsx
src/pages/Scan.jsx
src/pages/ScanResult.jsx
src/security/dataMasking.js
src/security/inputValidator.js
src/security/piiDetector.js
src/security/urlSanitizer.js
src/services/api.js
src/services/authService.js
src/services/reportService.js
src/services/scanService.js
src/utils/constants.js
src/utils/ocrExtractor.js
src/utils/offlineDetector.js
src/utils/urlExtractor.js
tests/security.test.js
tests/browser/app.spec.js
tests/browser/api.spec.js
```

Generated output is ignored: `dist/`, `public/ocr/`, `test-artifacts/`, `test-results/`, `.npm-cache/`, and `node_modules/`.

## Verification results

Verified on 4 December 2026 with Node 24 and installed Google Chrome:

- `npm run build`: passed; all routes compile, local OCR assets included, no oversized-chunk warning.
- `npm test`: 7/7 passed for masking, remasking/idempotence, sensitive URL values, unsafe URL rejection, validation, and translation-key/interpolation parity.
- `npm run test:browser`: 6/6 passed for landing/navigation, themes/languages, demo scans, interactive evidence, downloads, consent saving, charts, filters/deletion, privacy controls, registration validation, protected/missing routes, and responsive workspace pages in English/Kannada at 320 px and 768 px.
- Actual screenshot text extraction passed in English and combined Kannada/English OCR modes using the locally served engine/language assets; the fixture image contains English text. Kannada-language recognition quality should be reviewed with representative real Kannada screenshots.
- `npm run test:api`: 2/2 passed using intercepted HTTP fixtures, covering authentication integration, sanitized JSON-only scan/screenshot payloads, remasking after editing, unknown risk, consent saving, cloud preference enforcement, and visible service failure without a demo fallback.
- Vite development server returned HTTP 200. Desktop/mobile screenshots were visually reviewed. App content is rendered as React text; source inspection found no executable rendering of submitted HTML, credential persistence, or direct privileged AWS calls.

These checks validate frontend behavior. Live FastAPI/AWS integration, backend session/cookie configuration, report ownership checks, and production retention/deletion behavior remain unverified because the backend implementation is empty. Only Chrome was browser-tested.
