# ScamShield AI

A React application for reviewing suspicious messages, URLs, and screenshots, with English and Kannada interfaces, browser-local OCR, privacy controls, and an explicit demo mode.

The frontend is implemented. The Python backend, datasets, evaluation, infrastructure, and project documentation directories currently contain scaffolding. Real authentication, AI analysis, and durable report storage require a separately implemented backend.

## Run the frontend

Requires Node.js 20.19+ or 22.12+; Node.js 24 is used in CI.

```sh
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite and select **Explore demo** to try the provided examples. See the [frontend documentation](frontend/README.md) for routes, API expectations, privacy behavior, and browser tests.

## Verify

```sh
cd frontend
npm test
npm run build
```

GitHub Actions runs these checks on pushes and pull requests. Generated OCR assets are prepared automatically from installed dependencies; dependencies, build output, and local configuration are excluded from Git.

## Project structure

- `frontend/`: React, Vite, Tailwind CSS, translations, OCR, and tests.
- `backend/`: Python API scaffolding.
- `datasets/` and `evaluation/`: dataset and evaluation scaffolding.
- `infrastructure/` and `docs/`: infrastructure and documentation scaffolding.

For backend integration, copy `frontend/.env.example` to `frontend/.env.local` and set the public `VITE_API_BASE_URL`. Keep credentials and secrets out of frontend variables and committed files.
